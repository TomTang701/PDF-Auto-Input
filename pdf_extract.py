"""PDFium-backed geometry. Selection coordinates are normalized visual page coordinates."""
from __future__ import annotations
from dataclasses import dataclass
from statistics import median
from pathlib import Path
import ctypes
import math
import unicodedata
import pypdfium2 as pdfium
from pypdfium2._helpers.bitmap import PdfPosConv

def normalize_selection(rect, origin, size):
    """Translate a (possibly reversed) canvas rectangle to [0,1]²."""
    x1,y1,x2,y2 = rect
    ox,oy = origin
    w,h = size
    if w <= 0 or h <= 0:
        raise ValueError("Invalid page size")
    def clip(v): return max(0.0, min(1.0, v))
    xs = sorted((clip((x1-ox)/w),clip((x2-ox)/w)))
    ys = sorted((clip((y1-oy)/h),clip((y2-oy)/h)))
    return xs[0],ys[0],xs[1],ys[1]

@dataclass(frozen=True)
class Glyph:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    baseline: float
    advance: tuple[float,float,float] | None = None
    @property
    def cx(self): return (self.x0+self.x1)/2
    @property
    def cy(self): return (self.y0+self.y1)/2
    @property
    def height(self): return self.y1-self.y0

def _has_gap(left, right, fallback):
    """Use typographic advance, not the ink gap between glyphs.

    Narrow glyphs such as '1' and 'I' have large side bearings despite
    contiguous text. A pair-local gap threshold is invariant to the selection.
    Tight boxes remain authoritative for hit-testing and highlighting.
    """
    if left.advance is not None and right.advance is not None:
        _,end,h1=left.advance
        start,_,h2=right.advance
        return start-end>max(.5,min(h1,h2)*.18)
    return right.x0-left.x1>fallback

class PDFDocument:
    def __init__(self, path: str | Path):
        self._doc = pdfium.PdfDocument(str(path))
        self._page = None
        if not len(self._doc):
            self.close()
            raise ValueError("PDF has no pages")
    def __len__(self): return len(self._doc)
    def page(self, index):
        if not 0 <= index < len(self): raise IndexError(index)
        if self._page is not None:
            self._page.close()
            self._page=None
        raw=self._doc[index]
        try:self._page=PageView(raw)
        except Exception:
            raw.close()
            raise
        return self._page
    def search_page(self,index,query,limit=10000):
        """Search temporary page without changing the current rendered PageView."""
        if not 0<=index<len(self):raise IndexError(index)
        if not query or limit<=0:return ()
        if "\x00" in query or len(query)>256:raise ValueError("Invalid search query")
        raw=self._doc[index]
        view=None
        try:
            # The native search can reject a nonmatching page without enumerating every glyph.
            textpage=raw.get_textpage();searcher=None
            try:
                searcher=textpage.search(query)
                if searcher.get_next() is None:return ()
            finally:
                if searcher is not None:searcher.close()
                textpage.close()
            view=PageView(raw)
            return view.find_text(query,limit)
        finally:
            if view is not None:view.close()
            else:raw.close()
    def close(self):
        if self._page:
            self._page.close()
            self._page = None
        self._doc.close()

class PageView:
    def __init__(self,page):
        self._page=page
        self.width,self.height=page.get_size()
        # Independent high-resolution reference. PDFium accounts for CropBox and /Rotate.
        pxw,pxh=max(1,round(self.width*16)),max(1,round(self.height*16))
        conv=PdfPosConv(page,(0,0,pxw,pxh,0))
        # Recover an affine transform using three exact inverse-map corners.
        a=conv.to_page(0,0); b=conv.to_page(pxw,0); c=conv.to_page(0,pxh)
        ux,uy=b[0]-a[0],b[1]-a[1]
        vx,vy=c[0]-a[0],c[1]-a[1]
        det=ux*vy-uy*vx
        if abs(det)<1e-12: raise ValueError("Invalid page coordinate transform")
        def project(x,y):
            dx,dy=x-a[0],y-a[1]
            return ((dx*vy-dy*vx)/det*self.width, (ux*dy-uy*dx)/det*self.height)
        textpage=page.get_textpage()
        glyphs=[];indexed={}
        try:
            for i in range(textpage.count_chars()):
                value=pdfium.raw.FPDFText_GetUnicode(textpage,i)
                if not 0 < value <= 0x10ffff or 0xd800 <= value <= 0xdfff: continue
                ch=chr(value)
                if ch in '\r\n\t' or unicodedata.category(ch) in ('Cc','Cs','Cn'): continue
                # Generated spaces are inferred from geometry rather than PDFium's cross-column gaps.
                if ch == ' ' and pdfium.raw.FPDFText_IsGenerated(textpage,i)==1: continue
                try:
                    l,b,r,t=textpage.get_charbox(i, loose=ch.isspace())
                except pdfium.PdfiumError: continue
                corners=[project(x,y) for x in (l,r) for y in (b,t)]
                xs,ys=zip(*corners)
                x0,x1=min(xs),max(xs); y0,y1=min(ys),max(ys)
                ox,oy=ctypes.c_double(),ctypes.c_double()
                ok=pdfium.raw.FPDFText_GetCharOrigin(textpage,i,ox,oy)
                baseline=project(ox.value,oy.value)[1] if ok else y1
                advance=None
                if not ch.isspace():
                    try:
                        al,ab,ar,at=textpage.get_charbox(i,loose=True)
                        ax,ay=zip(*(project(x,y) for x in (al,ar) for y in (ab,at)))
                        lo,hi,ah=min(ax),max(ax),max(ay)-min(ay)
                        if hi>lo and ah>0 and all(math.isfinite(z) for z in (lo,hi,ah)):
                            advance=(lo,hi,ah)
                    except pdfium.PdfiumError: pass
                if all(math.isfinite(z) for z in (x0,x1,y0,y1,baseline)):
                    g=Glyph(ch,x0,y0,x1,y1,baseline,advance);glyphs.append(g);indexed[i]=g
        finally: textpage.close()
        self.glyphs=glyphs;self._indexed=indexed
        self._smart_tokens=None
        self._row_positions=None
        self._visual_rows_cache=None
    @property
    def has_text(self): return any(g.text.strip() for g in self.glyphs)
    def render(self, scale=1):
        if not .1 <= scale <= 5: raise ValueError("Zoom outside supported range")
        if self.width*self.height*scale*scale > 30_000_000: raise ValueError("Page too large at this zoom; zoom out")
        bmp=self._page.render(scale=scale)
        try: return bmp.to_pil().copy()
        finally: bmp.close()
    def find_text(self,query,limit=10000):
        """Native case-insensitive PDF text search with geometry of exact matched characters."""
        if not query or limit<=0 or not self.has_text:return ()
        if "\x00" in query or len(query)>256:raise ValueError("Invalid search query")
        textpage=self._page.get_textpage();searcher=None;matches=[]
        try:
            searcher=textpage.search(query)
            while len(matches)<limit:
                hit=searcher.get_next()
                if hit is None:break
                start,count=hit
                glyphs=[self._indexed[i] for i in range(start,start+count) if i in self._indexed]
                if not glyphs:continue
                rows,_=self._rows(glyphs);rects=[]
                for row in rows:
                    l=max(0,min(g.x0 for g in row)/self.width);t=max(0,min(g.y0 for g in row)/self.height)
                    r=min(1,max(g.x1 for g in row)/self.width);b=min(1,max(g.y1 for g in row)/self.height)
                    if l<r and t<b:rects.append((l,t,r,b))
                if rects:matches.append(tuple(rects))
        finally:
            if searcher is not None:searcher.close()
            textpage.close()
        # Visual page order, independent of the PDF's internal object order.
        return tuple(sorted(matches,key=lambda r:(r[0][1],r[0][0])))
    def extract(self,rect):
        return self._format(self._free_glyphs(rect))
    def _free_glyphs(self,rect):
        l,t,r,b=rect;l*=self.width;r*=self.width;t*=self.height;b*=self.height
        return [g for g in self.glyphs if l<=g.cx<=r and t<=g.cy<=b]
    def _rows(self, glyphs):
        heights=[g.height for g in glyphs if g.height>0 and not g.text.isspace()]
        font_height=median(heights) if heights else 8
        tol=max(1.5,min(5,font_height*.45))
        rows=[]
        for g in sorted(glyphs,key=lambda q:(q.baseline,q.x0)):
            if not rows or abs(g.baseline-rows[-1][0].baseline)>tol:
                rows.append([g])
            else: rows[-1].append(g)
        for row in rows:row.sort(key=lambda g:(g.x0,g.y0))
        return rows,font_height
    def _visual_rows(self):
        if self._visual_rows_cache is None:
            rows,font_height=self._rows(self.glyphs)
            rows=[row for row in rows if any(g.text.strip() for g in row)]
            rows.sort(key=lambda row:median(g.cy for g in row if g.text.strip()))
            self._visual_rows_cache=rows,font_height
        return self._visual_rows_cache
    @property
    def row_positions(self):
        """Normalized centers of actual visible text rows; one number per visual baseline."""
        if self._row_positions is None:
            rows,_=self._visual_rows()
            self._row_positions=tuple(median(g.cy for g in row if g.text.strip())/self.height for row in rows)
        return self._row_positions
    def _format(self,picked):
        return self._format_located(picked)[0]
    def _format_located(self,picked):
        if not picked:return "",()
        rows,font_height=self._rows(picked)
        lines=[];locations=[]
        for row in rows:
            chars=[];prev=None
            for g in row:
                if prev and not prev.text.isspace() and not g.text.isspace():
                    if _has_gap(prev,g,max(2.0,font_height*.45)):chars.append(" ")
                chars.append(g.text);prev=g
            lines.append("".join(chars))
            locations.append((max(0,min(g.x0 for g in row)/self.width),max(0,min(g.y0 for g in row)/self.height),
                              min(1,max(g.x1 for g in row)/self.width),min(1,max(g.y1 for g in row)/self.height)))
        return "\n".join(lines),tuple(locations)
    def _tokens(self):
        if self._smart_tokens is None:
            rows,font_height=self._visual_rows()
            tokens=[]
            self._smart_spaces={}
            for row_id,row in enumerate(rows):
                self._smart_spaces[row_id]=tuple(g for g in row if g.text.isspace())
                group=[];prev=None
                for g in row:
                    # A whitespace or pronounced gap is a boundary; do not merge neighboring cells.
                    numeric_chars="0123456789.,$€£¥+−-()/:%"
                    numeric_pair=prev and prev.text in numeric_chars and g.text in numeric_chars
                    gap_limit=max(2.0,font_height*(.65 if numeric_pair else .35))
                    if g.text.isspace() or (prev and _has_gap(prev,g,gap_limit)):
                        if group:tokens.append((row_id,group));group=[]
                    if not g.text.isspace():group.append(g)
                    prev=g if not g.text.isspace() else None
                if group:tokens.append((row_id,group))
            self._smart_tokens=tuple((row_id,tuple(group),(min(g.x0 for g in group),min(g.y0 for g in group),max(g.x1 for g in group),max(g.y1 for g in group))) for row_id,group in tokens)
        return self._smart_tokens
    def _picked_tokens(self,rect):
        l,t,r,b=rect;l*=self.width;r*=self.width;t*=self.height;b*=self.height
        for row_id,group,(x0,y0,x1,y1) in self._tokens():
            if not t<=(y0+y1)/2<=b:continue
            span=x1-x0
            if span<=0 or max(0,min(r,x1)-max(l,x0))<span*.55:continue
            yield row_id,group,(x0,y0,x1,y1)
    def edge_warning_count(self,rect,smart=False):
        """Advisory only: count materially cut glyphs or excluded smart tokens.

        Ignore whitespace, mere touches and tiny slivers. Smart selections snap
        included tokens whole, so only a materially intersected, excluded
        token is ambiguous. Never modify the picked text or selected geometry.
        """
        l,t,r,b=rect;l*=self.width;r*=self.width;t*=self.height;b*=self.height
        if l>=r or t>=b:return 0
        boxes=(box for _,_,box in self._tokens()) if smart else (
            (g.x0,g.y0,g.x1,g.y1) for g in self.glyphs if g.text.strip())
        count=0
        for x0,y0,x1,y1 in boxes:
            w,h=x1-x0,y1-y0
            if w<=0 or h<=0:continue
            hx=max(0,min(r,x1)-max(l,x0))/w
            hy=max(0,min(b,y1)-max(t,y0))/h
            if hx*hy<.12:continue
            if smart:
                if t<=(y0+y1)/2<=b and hx>=.55:continue
            elif hx*hy>=.88:continue
            count+=1
        return count
    def selected_rows(self,rect,smart=False):
        """Source-row numbers with actually selected nonspace glyphs/tokens."""
        if smart:return tuple(sorted({row_id+1 for row_id,_,_ in self._picked_tokens(rect)}))
        l,t,r,b=rect;l*=self.width;r*=self.width;t*=self.height;b*=self.height
        rows,_=self._visual_rows()
        return tuple(i for i,row in enumerate(rows,1) if any(g.text.strip() and l<=g.cx<=r and t<=g.cy<=b for g in row))
    def smart_extract(self,rect):
        """Select whole tokens by majority horizontal overlap and vertical center.

        Return original text and normalized token rectangles for honest highlighting.
        A token barely touched at the side is excluded rather than snapping into another column.
        """
        picked,boxes=self._smart_glyphs(rect)
        return self._format(picked),boxes
    def smart_boxes(self,rect):
        """Preview geometry only; do not reconstruct strings on pointer motion."""
        return tuple((x0/self.width,y0/self.height,x1/self.width,y1/self.height)
                     for _,_,(x0,y0,x1,y1) in self._picked_tokens(rect))
    def _smart_glyphs(self,rect):
        picked=[];boxes=[];selected_bounds={}
        for row_id,group,(x0,y0,x1,y1) in self._picked_tokens(rect):
            picked.extend(group)
            lo,hi=selected_bounds.get(row_id,(x0,x1))
            selected_bounds[row_id]=(min(lo,x0),max(hi,x1))
            boxes.append((x0/self.width,y0/self.height,x1/self.width,y1/self.height))
        # Preserve explicit source spaces between selected tokens, not exterior padding.
        for row_id,(lo,hi) in selected_bounds.items():
            picked.extend(g for g in self._smart_spaces[row_id] if lo<g.cx<hi)
        return picked,tuple(boxes)
    def extract_with_locations(self,rect,smart=False):
        picked=self._smart_glyphs(rect)[0] if smart else self._free_glyphs(rect)
        return self._format_located(picked)
    def close(self): self._page.close()
