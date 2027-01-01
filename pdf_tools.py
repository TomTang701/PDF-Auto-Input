"""PDF navigation helpers: independent search and a passive optical-style loupe."""
from __future__ import annotations
from dataclasses import dataclass
from math import sqrt
import sys
if sys.platform=="win32":
    import ctypes
    _key_state=ctypes.WinDLL("user32").GetAsyncKeyState
    _key_state.argtypes=[ctypes.c_int];_key_state.restype=ctypes.c_short
else:_key_state=None

def alt_physically_down(held=False):
    # Ignore Tk modifier flags (NumLock/other modifiers can have overlapping masks).
    return bool(_key_state(0x12)&0x8000) if _key_state is not None else bool(held)
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from i18n import translate

def lens_visible(inside,gesturing,zoom,automatic,manual):
    return bool(inside and (manual or (automatic and gesturing and zoom<=100)))

def lens_position(x,y,w,h,lw,lh,gap=15):
    """Find a fully visible location that never covers the actual cursor."""
    inset=4
    if w<lw+2*inset or h<lh+2*inset:return None
    for a,b in ((x+gap,y+gap),(x-lw-gap,y+gap),(x+gap,y-lh-gap),(x-lw-gap,y-lh-gap)):
        a=max(inset,min(w-lw-inset,a));b=max(inset,min(h-lh-inset,b))
        if not (a<=x<=a+lw and b<=y<=b+lh):return round(a),round(b)
    return None

def lens_image(source,point,preview_size,size,factor=3):
    """Sample original-render coordinates, padding page edges instead of shifting the crosshair."""
    cx,cy=point;pw,ph=preview_size;lw,lh=size
    sw,sh=source.size
    x,y=cx*sw,cy*sh
    hx,hy=lw*sw/(pw*factor*2),lh*sh/(ph*factor*2)
    # PIL EXTENT produces exactly the requested output, retaining center even near an edge.
    return (source if source.mode=="RGB" else source.convert("RGB")).transform(size,Image.Transform.EXTENT,(x-hx,y-hy,x+hx,y+hy),
        resample=Image.Resampling.BICUBIC,fillcolor="white")

class Loupe:
    """Canvas-only overlay. No independent window, focus, input or geometry changes."""
    def __init__(self,app):
        self.app=app;self.canvas=app.canvas;self.root=app.root
        self.request=None;self.pending=None;self.photo=None;self.cached=None;self.key=None;self.held=False;self.manual_timer=None;self.last_pointer=None
        self.canvas.bind("<Leave>",lambda _:self.hide(),add="+")
        self.root.bind("<KeyPress-Alt_L>",self.press,add="+");self.root.bind("<KeyPress-Alt_R>",self.press,add="+")
        self.root.bind("<KeyRelease-Alt_L>",self.release,add="+");self.root.bind("<KeyRelease-Alt_R>",self.release,add="+")
        self.root.bind("<FocusOut>",self.focus_out,add="+")
    def focus_out(self,_=None):
        # FocusOut can also mean a child widget gained focus. Recheck after dispatch.
        if not self.app.closing:
            self.root.after_idle(self._check_focus)
    def _check_focus(self):
        if self.app.closing:return
        focused=self.root.focus_get()
        if focused is None or focused.winfo_toplevel()!=self.root:self.release()
    def _manual_down(self):
        return alt_physically_down(self.held)
    def _pointer(self):
        return (self.canvas.winfo_pointerx()-self.canvas.winfo_rootx(),
                self.canvas.winfo_pointery()-self.canvas.winfo_rooty())
    def press(self,_=None):
        self.held=True
        if not self._manual_down():return
        x,y=self._pointer()
        if 0<=x<self.canvas.winfo_width() and 0<=y<self.canvas.winfo_height():
            self.move(x,y,True);self._track_manual()
            return "break"
    def release(self,_=None):
        was_active=self.held or self.manual_timer is not None
        self.held=False;self.last_pointer=None
        if self.manual_timer is not None:
            try:self.root.after_cancel(self.manual_timer)
            except tk.TclError:pass
            self.manual_timer=None
        self.hide()
        if was_active:return "break"
    def _track_manual(self):
        if self.manual_timer is None:self.manual_timer=self.root.after(30,self._manual_tick)
    def _manual_tick(self):
        self.manual_timer=None
        if self.app.closing or self.app.engine.active or self.app.modal_busy or not self._manual_down():
            self.release();return
        # Poll only while physical Alt is down; Tk may not deliver every Alt-motion event.
        p=self._pointer()
        if p!=self.last_pointer:
            self.last_pointer=p;self.move(*p,True)
        self._track_manual()
    def motion(self,event):
        manual=self._manual_down()
        if manual:self._track_manual()
        self.move(event.x,event.y,manual)
    def move(self,x,y,manual=False):
        app=self.app;c=self.canvas
        if app.closing or app.engine.active or app.modal_busy or not app.view or app.preview_image is None:
            self.hide();return
        px=c.canvasx(x)-app.margin;py=c.canvasy(y)-app.margin
        w,h=app.image_size
        inside=0<=x<c.winfo_width() and 0<=y<c.winfo_height() and 0<=px<w and 0<=py<h
        gesture=app.drag_start is not None or app.smart_first is not None or app.smart_edit is not None
        if not lens_visible(inside,gesture,app.zoom,app.loupe_var.get(),manual):
            self.hide();return
        self.request=(x,y,(px/w,py/h))
        if self.pending is None:self.pending=self.root.after(16,self.render_now)
    def render_now(self):
        if self.pending is not None:
            try:self.root.after_cancel(self.pending)
            except tk.TclError:pass
        self.pending=None
        if self.request is None:return
        x,y,point=self.request;app=self.app;c=self.canvas
        if app.closing or app.engine.active or app.modal_busy or not app.view:self.hide();return
        gesture=app.drag_start is not None or app.smart_first is not None or app.smart_edit is not None
        if not lens_visible(True,gesture,app.zoom,app.loupe_var.get(),self._manual_down()):
            self.hide();return
        # 180×126 CSS-like Tk pixels; keep overlay inside preview and away from real pointer.
        size=(180,126)
        position=lens_position(x,y,c.winfo_width(),c.winfo_height(),*size)
        if position is None:self.hide();return
        try:
            key=(app.view,app.zoom)
            if key!=self.key:
                self.key=key;self.cached=None
                # Cache one bounded higher-resolution page, no per-motion PDFium rendering.
                scale=min(5,max(2.5,app.zoom/100*3),sqrt(10_000_000/max(1,app.view.width*app.view.height)))
                if scale>app.zoom/100*1.1:
                    try:self.cached=app.view.render(scale).convert("RGB")
                    except Exception:pass
            source=self.cached if self.cached is not None else app.preview_image
            image=lens_image(source,point,app.image_size,size)
            self.photo=ImageTk.PhotoImage(image,master=c)
        except Exception:
            self.hide();return
        a,b=position;a,b=c.canvasx(a),c.canvasy(b);w,h=size
        c.delete("loupe")
        c.create_rectangle(a-2,b-2,a+w+2,b+h+2,fill="#ffffff",outline="#164e63",width=2,tags="loupe")
        c.create_image(a,b,image=self.photo,anchor="nw",tags="loupe")
        cx,cy=a+w/2,b+h/2
        for dx,dy in ((-15,0),(15,0),(0,-15),(0,15)):
            c.create_line(cx+dx,cy+dy,cx+dx/3,cy+dy/3,fill="#b91c1c",width=2,tags="loupe")
        c.tag_raise("loupe")
    def hide(self):
        if self.pending is not None:
            try:self.root.after_cancel(self.pending)
            except tk.TclError:pass
        self.pending=None;self.request=None;self.photo=None
        if self.canvas.winfo_exists():self.canvas.delete("loupe")
    def reset(self):
        self.release();self.cached=None;self.key=None

@dataclass(frozen=True)
class Match:
    page:int
    rects:tuple

class PDFSearch:
    LIMIT=10000
    def __init__(self,app,parent):
        self.app=app;self.root=app.root;self.busy=False;self.results=[];self.current=-1
        self.pending=None;self.document=None;self.page=0;self.errors=0;self.truncated=False;self.term=""
        self.query=tk.StringVar();self.query.trace_add("write",self._query_changed)
        self.status=tk.StringVar();self.status_raw=""
        self.frame=ttk.Frame(parent);self.parent=parent
        controls=ttk.Frame(self.frame);controls.pack(fill="x",pady=(1,3))
        self.entry=ttk.Entry(controls,textvariable=self.query,width=10);self.entry.pack(side="left",fill="x",expand=True)
        self.entry.bind("<Return>",self.enter)
        self.entry.bind("<Shift-Return>",lambda _:self.next(-1))
        self.find=ttk.Button(controls,text="Find",command=self.start);self.find.pack(side="left",padx=3)
        self.prev=ttk.Button(controls,text="‹",width=2,command=lambda:self.next(-1));self.prev.pack(side="left")
        self.next_btn=ttk.Button(controls,text="›",width=2,command=lambda:self.next(1));self.next_btn.pack(side="left")
        self.close_btn=ttk.Button(controls,text="×",width=2,command=self.hide);self.close_btn.pack(side="left",padx=(3,0))
        ttk.Label(self.frame,textvariable=self.status,style="Subtitle.TLabel").pack(anchor="w")
        self.entry.bind("<Escape>",lambda _:self.hide())
        self.refresh()
    def tr(self,text):return translate(self.app.language,text)
    def refresh(self):
        self.find.configure(text=self.tr("Find"))
        self._render_status()
        self._buttons()
    def _render_status(self):
        # Keep search completeness warnings through language changes and navigation.
        parts=[self.tr(self.status_raw)]
        if self.results and not self.busy and self.status_raw:
            if self.truncated:parts.append(self.tr("Result limit reached"))
            if self.errors:parts.append(self.tr("Some pages could not be read"))
        self.status.set(" • ".join(parts))
    def _set(self,text):
        self.status_raw=text;self._render_status();self._buttons()
    def _buttons(self):
        state="normal" if self.results and not self.busy else "disabled"
        self.prev.configure(state=state);self.next_btn.configure(state=state)
    def toggle(self):
        if self.app.engine.active or self.app.modal_busy:return
        if self.frame.winfo_ismapped():self.hide()
        else:
            self.frame.pack(fill="x",before=self.app.capturebar,pady=(0,4))
            self.entry.focus_set();self.entry.selection_range(0,"end")
    def hide(self):
        self.reset();self.frame.pack_forget()
    def reset(self):
        if self.pending is not None:
            try:self.root.after_cancel(self.pending)
            except tk.TclError:pass
        self.pending=None;self.busy=False;self.results=[];self.current=-1;self.document=None;self.term=""
        self.page=0;self.errors=0;self.truncated=False
        self.app.canvas.delete("search-match");self._set("")
    def _query_changed(self,*_):
        if hasattr(self,"status_raw"):self.reset()
    def enter(self,_=None):
        if self.query.get().strip()==self.term and self.results and not self.busy:self.next(1)
        else:self.start()
        return "break"
    def _safe(self):
        a=self.app
        return not (a.closing or a.engine.active or a.modal_busy or a.drag_start is not None or a.smart_first is not None or a.smart_edit is not None)
    def start(self):
        self.reset();query=self.query.get().strip()
        if not query or not self.app.doc or not self._safe():
            self._set("Open a PDF and enter a search term" if not self.app.doc or not query else "Finish the current action before searching");return
        if len(query)>256 or "\x00" in query:
            self._set("Search term must contain 1–256 characters");return
        self.term=query;self.document=self.app.doc;self.page=0;self.errors=0;self.truncated=False;self.busy=True
        self._set(f"Searching page 1 of {len(self.document)}")
        self.pending=self.root.after(1,self._step)
    def _step(self):
        self.pending=None
        if self.app.closing or self.document is not self.app.doc or not self.busy:self.reset();return
        if self.app.engine.active:
            self.pending=self.root.after(100,self._step);return
        if self.page>=len(self.document) or self.truncated:
            self.busy=False
            if self.results:
                if self._safe():self.next(1)
                else:self._counter()
            else:self._set("No matches found" if not self.errors else "No matches found; some pages could not be read")
            return
        try:
            # Probe one additional match, even at the cap, to distinguish an
            # exact count from an incomplete result list. Remain page-at-a-time.
            remaining=self.LIMIT-len(self.results)
            if self.page==self.app.index and self.app.view:
                items=self.app.view.find_text(self.term,remaining+1)
            else:items=self.document.search_page(self.page,self.term,remaining+1)
            self.results.extend(Match(self.page,rects) for rects in items[:remaining])
            self.truncated=len(items)>remaining
        except Exception:self.errors+=1
        self.page+=1
        self._set(f"Searching page {min(self.page+1,len(self.document))} of {len(self.document)}")
        self.pending=self.root.after(1,self._step)
    def _counter(self):
        total=len(self.results)
        if self.current<0:self._set(f"{total} matches found")
        else:self._set(f"Match {self.current+1} / {total} • page {self.results[self.current].page+1}")
    def next(self,d):
        if not self.results or self.busy or not self._safe():return "break"
        index=(self.current+d)%len(self.results) if self.current>=0 else (0 if d>0 else len(self.results)-1)
        result=self.results[index]
        if result.page!=self.app.index:self.app.goto(result.page)
        if result.page!=self.app.index:return "break"
        self.current=index;self.draw()
        rect=result.rects[0];x,y=self.app._canvas_xy(((rect[0]+rect[2])/2,(rect[1]+rect[3])/2))
        w,h=self.app.image_size;c=self.app.canvas
        margin=self.app.margin
        c.xview_moveto(max(0,(x-c.winfo_width()/2)/(w+2*margin)))
        c.yview_moveto(max(0,(y-c.winfo_height()/2)/(h+2*margin)))
        self._counter();return "break"
    def draw(self):
        c=self.app.canvas;c.delete("search-match")
        if not 0<=self.current<len(self.results) or not self.app.view:return
        result=self.results[self.current]
        if result.page!=self.app.index:return
        for rect in result.rects:
            l,t=self.app._canvas_xy(rect[:2]);r,b=self.app._canvas_xy(rect[2:])
            c.create_rectangle(l-2,t-2,r+2,b+2,outline="#7c3aed",width=3,tags="search-match")
