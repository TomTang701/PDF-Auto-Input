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
    @property
    def cx(self): return (self.x0+self.x1)/2
    @property
    def cy(self): return (self.y0+self.y1)/2
    @property
    def height(self): return self.y1-self.y0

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
        glyphs=[]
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
                if all(math.isfinite(z) for z in (x0,x1,y0,y1,baseline)):
                    glyphs.append(Glyph(ch,x0,y0,x1,y1,baseline))
        finally: textpage.close()
        self.glyphs=glyphs
    @property
    def has_text(self): return any(g.text.strip() for g in self.glyphs)
    def render(self, scale=1):
        if not .1 <= scale <= 5: raise ValueError("Zoom outside supported range")
        if self.width*self.height*scale*scale > 30_000_000: raise ValueError("Page too large at this zoom; zoom out")
        bmp=self._page.render(scale=scale)
        try: return bmp.to_pil().copy()
        finally: bmp.close()
    def extract(self,rect):
        l,t,r,b=rect
        l,r=l*self.width,r*self.width
        t,b=t*self.height,b*self.height
        picked=[g for g in self.glyphs if l<=g.cx<=r and t<=g.cy<=b]
        if not picked: return ""
        heights=[g.height for g in picked if g.height>0 and not g.text.isspace()]
        font_height=median(heights) if heights else 8
        tol=max(1.5,min(5,font_height*.45))
        rows=[]
        for g in sorted(picked,key=lambda q:(q.baseline,q.x0)):
            if not rows or abs(g.baseline-rows[-1][0].baseline)>tol:
                rows.append([g])
            else: rows[-1].append(g)
        lines=[]
        for row in rows:
            row.sort(key=lambda g:(g.x0,g.y0))
            chars=[]; prev=None
            for g in row:
                if prev and not prev.text.isspace() and not g.text.isspace():
                    gap=g.x0-prev.x1
                    if gap>max(2.0,font_height*.45): chars.append(" ")
                chars.append(g.text)
                prev=g
            lines.append("".join(chars))
        return "\n".join(lines)
    def close(self): self._page.close()
