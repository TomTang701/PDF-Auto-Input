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

# Theme IDs are stable across locales; colors never affect PDF raster or data.
THEMES=("default","dark","xp","aero")
THEME_LABELS=("Default (light)","Dark","Windows XP","Windows 7")
_DEFAULT={
    "bg":"#edf2f6","field":"#ffffff","text":"#243746","muted":"#475569",
    "title":"#163649","label":"#36566c","border":"#cbd5e1","canvas":"#dce5ed",
    "gutter":"#e7eef4","disabled":"#e2e8ee","disabled_text":"#64748b",
    "hover":"#e4eef3","pressed":"#d6e3e9","select":"#cfe5fa","select_text":"#102a43",
    "primary":"#0f766e","primary_hover":"#0b8177","primary_pressed":"#115e59",
    "success":"#0f766e","blue":"#1d4ed8","amber":"#92400e","orange":"#d97706",
    "done_bg":"#d0f0e9","next_bg":"#dbeafe","partial_bg":"#fef3c7",
    "pdf_row_bg":"#a7f3d0","pdf_row_fg":"#065f46",
    "stop_bg":"#fff4f0","stop_fg":"#9f3324","stop_hover":"#fee2d9","stop_pressed":"#f4c7ba",
    "error":"#b91c1c","trough":"#dbe5ec","relief":"raised",
}
_OVERRIDES={
    "dark":{
        "bg":"#202933","field":"#151c24","text":"#e6edf3","muted":"#aebdcc",
        "title":"#edf6ff","label":"#d2e0eb","border":"#4c6072","canvas":"#101820",
        "gutter":"#273747","disabled":"#303d49","disabled_text":"#9aaab9",
        "hover":"#384c60","pressed":"#445b70","select":"#315d87","select_text":"#ffffff",
        "primary":"#08796e","primary_hover":"#096e65","primary_pressed":"#07584f",
        "success":"#80e0cb","blue":"#96c5ff","amber":"#ffd18a","orange":"#ffc167",
        "done_bg":"#19483e","next_bg":"#223e61","partial_bg":"#513b20",
        "pdf_row_bg":"#19483e","pdf_row_fg":"#9ee9d3",
        "stop_bg":"#472d2d","stop_fg":"#ffbab0","stop_hover":"#633c3c","stop_pressed":"#743f3f",
        "error":"#ffaea5","trough":"#344656",
    },
    "xp":{
        "bg":"#ece9d8","field":"#ffffff","text":"#18283e","title":"#003b91",
        "label":"#174c9d","border":"#8ca6c7","canvas":"#d1e1f3","gutter":"#dfe8f1",
        "hover":"#e0edff","pressed":"#b7d3f7","select":"#2868c4","select_text":"#ffffff",
        "primary":"#2458a7","primary_hover":"#1c4f99","primary_pressed":"#16407e",
        "trough":"#d7dfed","disabled":"#e0dfd5","disabled_text":"#626b75","relief":"raised",
    },
    "aero":{
        "bg":"#e6eff8","field":"#f9fcff","text":"#1f354b","title":"#164f83",
        "label":"#315e86","border":"#a9c2d8","canvas":"#c9ddec","gutter":"#d6e7f4",
        "hover":"#d8eefb","pressed":"#b8dcf1","select":"#bee4f8","select_text":"#12364f",
        "primary":"#206b9d","primary_hover":"#1a5e8a","primary_pressed":"#164e74",
        "trough":"#cde0ee","disabled":"#dbe6ee","relief":"raised",
    },
}
def theme_palette(name):
    return {**_DEFAULT,**_OVERRIDES.get(name,{})}
