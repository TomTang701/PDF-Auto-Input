"""Small responsive layout helpers; no application or financial state."""
from __future__ import annotations
import tkinter as tk

def flow_rows(widths,available,gap=6):
    rows=[];row=[];used=0
    for index,width in enumerate(widths):
        if row and used+gap+width>available:
            rows.append(tuple(row));row=[];used=0
        used+=width+(gap if row else 0);row.append(index)
    if row:rows.append(tuple(row))
    return rows

def sash_position(width,ratio,left_min,right_min):
    width=max(1,int(width))
    if width<left_min+right_min:
        return round(width*left_min/(left_min+right_min))
    return max(left_min,min(width-right_min,round(width*ratio)))

class Flow:
    """Wrap existing controls/groups by measured requested size, not text length."""
    def __init__(self,frame,widgets,gap=5):
        self.frame=frame;self.widgets=tuple(widgets);self.gap=gap;self.last=None
        self.pending=None
        frame.bind("<Configure>",self.schedule,add="+")
        frame.bind("<Destroy>",self.destroy,add="+")
        self.schedule()
    def schedule(self,_=None):
        if self.pending is None:
            self.pending=self.frame.after_idle(self.layout)
    def layout(self):
        self.pending=None
        if not self.frame.winfo_exists():return
        width=self.frame.winfo_width()
        if width<=1:return
        rows=flow_rows([w.winfo_reqwidth() for w in self.widgets],width,self.gap)
        sizes=tuple((w.winfo_reqwidth(),w.winfo_reqheight()) for w in self.widgets)
        signature=(width,rows,sizes)
        if signature==self.last:return
        self.last=signature
        y=0
        for row in rows:
            x=0
            row_height=max(sizes[i][1] for i in row)
            for i in row:
                w=self.widgets[i]; ww,hh=sizes[i]
                w.place(x=x,y=y+(row_height-hh)//2,width=min(ww,max(1,width-x)),height=hh)
                x+=ww+self.gap
            y+=row_height+3
        self.frame.configure(height=max(1,y))
    def destroy(self,event):
        if event.widget==self.frame and self.pending is not None:
            try:self.frame.after_cancel(self.pending)
            except tk.TclError:pass
            self.pending=None

class PaneSizer:
    """Persist a desired split ratio while ensuring both sides stay usable."""
    def __init__(self,pane,percent=55):
        self.pane=pane;self.percent=percent;self.pending=None;self.dragging=False
        pane.bind("<Configure>",self.schedule,add="+")
        pane.bind("<ButtonPress-1>",self.press,add="+")
        pane.bind("<ButtonRelease-1>",self.release,add="+")
        pane.bind("<Destroy>",self.destroy,add="+")
        self.schedule()
    def limits(self):
        # Tk scaling is pixels per point (96 DPI ~= 1.333). The minimum
        # physical sizes scale with fonts, gracefully dividing very small screens.
        factor=max(.9,float(self.pane.tk.call("tk","scaling"))/(96/72))
        return round(335*factor),round(390*factor)
    def schedule(self,_=None):
        if not self.dragging and self.pending is None:self.pending=self.pane.after_idle(self.apply)
    def apply(self):
        self.pending=None
        if not self.pane.winfo_exists() or self.dragging:return
        width=self.pane.winfo_width()
        if width<=1:return
        desired=sash_position(width,self.percent/100,*self.limits())
        if abs(self.pane.sashpos(0)-desired)>2:self.pane.sashpos(0,desired)
    def press(self,event):
        if self.pane.identify(event.x,event.y) not in ("",None):
            self.dragging=True
    def release(self,_=None):
        if not self.dragging:return
        self.dragging=False
        width=max(1,self.pane.winfo_width())
        self.percent=max(35,min(65,round(100*self.pane.sashpos(0)/width)))
        self.schedule()
    def destroy(self,event):
        if event.widget==self.pane and self.pending is not None:
            try:self.pane.after_cancel(self.pending)
            except tk.TclError:pass
            self.pending=None
