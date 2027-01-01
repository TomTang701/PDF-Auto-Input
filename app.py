"""PDF Auto Input - local Tk desktop application."""
from __future__ import annotations
from pathlib import Path
from datetime import date
from queue import Queue, Empty
import math
import sys
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import ImageTk
from pdf_extract import PDFDocument, normalize_selection
from source_tracking import SourceMap, SourceLocation
from smart_selection import MODES, Capture, edit_rect, handle_points, RowLabelIndex
from input_engine import Controller, Config, ACTIVE, MAX_SEQUENCE, validate_sequence, StartConfirmation, choose_hotkey_event
from key_actions import DISPLAY_KEYS, SingleKeyCapture, validate_control_sequence
from win_input import WindowsKeyboard, Hotkeys
from i18n import translate, choice_labels
from workbench import parse_page_range, BatchSession, BatchPage, BatchResult, review_context, Preferences, HOTKEY_CHOICES, validate_hotkeys, date_only_rows, generate_number_rows, complete_date_years, auto_complete_date_years

from updater import VERSION, apply_update, acknowledge_start, cleanup_finished
from update_ui import UpdateUI
from update_notice import UpdateNotice
from guide_ui import GuideUI
from pdf_tools import Loupe, PDFSearch
from ui_layout import Flow, PaneSizer, THEMES, THEME_LABELS, theme_palette

APP_TITLE=f"PDF Auto Input v{VERSION}"
MARGIN=16
ZOOMS=(50,75,100,125,150,175,200,250,300)

def tr(context,text):
    return translate(getattr(context,"language","en"),text)

def start_hint_text(language,key):
    return translate(language,"{key} again to start · Move mouse to cancel").format(key=key)

def static_text_widgets(parent):
    """Yield canonical static labels, excluding textvariables/user content."""
    for child in parent.winfo_children():
        try:
            text=child.cget("text")
            try:variable=child.cget("textvariable")
            except tk.TclError:variable=""
            if text and not variable:yield child,str(text)
        except (tk.TclError,TypeError):pass
        yield from static_text_widgets(child)

def translate_tree(context,parent):
    for widget,text in static_text_widgets(parent):
        widget.configure(text=tr(context,text))

class LocalChoice:
    """Display translated choices without ever changing persisted action IDs."""
    def __init__(self,context,widget,canonical,options):
        self.context=context;self.widget=widget;self.canonical=canonical
        self.options=tuple(options);self.display=tk.StringVar(widget)
        widget.configure(textvariable=self.display)
        self.canonical.trace_add("write",lambda *_:self.sync())
        widget.bind("<<ComboboxSelected>>",self.select,add="+")
        self.refresh()
    def refresh(self,options=None):
        if options is not None:self.options=tuple(options)
        self.labels=choice_labels(self.context.language,self.options)
        self.widget.configure(values=self.labels)
        self.sync()
    def sync(self):
        value=self.canonical.get()
        self.display.set(self.labels[self.options.index(value)] if value in self.options else tr(self.context,value))
    def select(self,_=None):
        idx=self.widget.current()
        if 0<=idx<len(self.options):self.canonical.set(self.options[idx])

def create_root():
    # Tk is DPI-aware on modern Windows; request per-monitor v2 before any HWND exists.
    if sys.platform=="win32":
        import ctypes
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError,OSError):
            try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except (AttributeError,OSError): pass
    try:
        from tkinterdnd2 import TkinterDnD
        class LocalRoot(tk.Tk,TkinterDnD.DnDWrapper): pass
        root=LocalRoot()
    except ImportError:
        root=tk.Tk()
    try:
        # Reuse mature TkDND extension; if it cannot load, Open PDF is still available.
        from tkinterdnd2 import TkinterDnD
        TkinterDnD._require(root)
        root._dnd_available=True
    except (ImportError,RuntimeError,tk.TclError):
        root._dnd_available=False
    return root

class Application:
    def __init__(self,root,preferences=None):
        self.root=root
        root.title(APP_TITLE)
        root.geometry("1280x900")
        root.minsize(880,600)
        self.doc=None
        self.view=None
        self.path=None
        self.index=0
        self.zoom=100
        self.image=None
        self.preview_image=None;self.margin=MARGIN
        self.image_size=(0,0)
        self.selection=None
        self.selected_text=""
        self.drag_start=None
        self.rect_id=None
        self.smart_regions={}
        self.source_map=SourceMap()
        self.source_focus=None
        self.source_row=None
        self.last_run_mark=None
        self.last_selection_cache=None
        self.last_selection_rows=set()
        self.row_label_index=None
        self.row_label_key=None
        self.smart_first=None
        self.smart_edit=None
        self.smart_preview=None
        self.smart_redraw=None
        self.pdf_gutter_pending=None
        self.queue=Queue()
        self.keyboard=WindowsKeyboard()
        self.engine=Controller(self.keyboard)
        self.preferences=preferences if preferences is not None else Preferences()
        self.zoom=self.preferences.settings["zoom"]
        self.language=self.preferences.language
        self.theme=self.preferences.settings["theme"]
        self.palette=theme_palette(self.theme)
        self.hotkeys=Hotkeys(self.queue,self.preferences.hotkeys)
        self.modal_busy=False
        self.input_needs_review=False
        self.row_action_manual=False
        self.date_prompt_panel=None
        self.start_confirmation=StartConfirmation()
        self.gutter_pending=None
        self.closing=False
        self.last_gutter_row=None
        self.after_id=None
        self.last_state=None
        self.raw_total=0
        self.dnd=bool(getattr(root,"_dnd_available",False))
        self._setup_style()
        self._create_widgets()
        self._apply_theme_surfaces()
        self._static_labels=list(static_text_widgets(root))
        self._apply_language()
        self._register_drop()
        root.protocol("WM_DELETE_WINDOW",self.close)
        self._refresh_status()
        self._poll()
    def _setup_style(self):
        style=ttk.Style(self.root)
        # One built-in toolkit theme with four deterministic palettes. PDF pages stay unmodified.
        if "clam" in style.theme_names():style.theme_use("clam")
        p=self.palette
        self.root.configure(bg=p["bg"])
        style.configure(".",background=p["bg"],foreground=p["text"],font=("Segoe UI",10),
                        bordercolor=p["border"],darkcolor=p["border"],lightcolor=p["bg"],
                        fieldbackground=p["field"],troughcolor=p["trough"],arrowcolor=p["text"],
                        selectbackground=p["select"],selectforeground=p["select_text"],focuscolor=p["primary"])
        style.configure("TFrame",background=p["bg"])
        style.configure("TLabel",background=p["bg"],foreground=p["text"])
        style.configure("TButton",padding=(7,3),background=p["field"],foreground=p["text"],borderwidth=1,relief=p["relief"])
        style.map("TButton",background=[("disabled",p["disabled"]),("pressed",p["pressed"]),("active",p["hover"])],foreground=[("disabled",p["disabled_text"])])
        style.configure("Tool.TButton",padding=(4,2))
        style.configure("Title.TLabel",font=("Segoe UI",17,"bold"),foreground=p["title"])
        style.configure("Subtitle.TLabel",font=("Segoe UI",9),foreground=p["muted"])
        style.configure("EdgeWarning.TLabel",font=("Segoe UI",9,"bold"),foreground=p["amber"])
        style.configure("State.TLabel",font=("Segoe UI",10,"bold"),foreground=p["success"])
        style.configure("Running.State.TLabel",foreground=p["blue"])
        style.configure("Stopped.State.TLabel",foreground=p["amber"])
        style.configure("Section.TLabel",font=("Segoe UI",11,"bold"),foreground=p["title"])
        style.configure("TLabelframe",background=p["bg"],bordercolor=p["border"],relief="solid")
        style.configure("TLabelframe.Label",background=p["bg"],foreground=p["label"],font=("Segoe UI",10,"bold"))
        style.configure("TCheckbutton",background=p["bg"],indicatorbackground=p["field"],padding=2)
        style.map("TCheckbutton",background=[("active",p["hover"])],foreground=[("disabled",p["disabled_text"])],
                  indicatorbackground=[("disabled",p["disabled"]),("selected",p["primary"])])
        for widget in ("TEntry","TCombobox","TSpinbox"):
            style.configure(widget,fieldbackground=p["field"],foreground=p["text"],insertcolor=p["text"],padding=2)
            style.map(widget,fieldbackground=[("disabled",p["disabled"]),("readonly",p["field"])],
                      foreground=[("disabled",p["disabled_text"]),("readonly",p["text"])],
                      selectbackground=[("!disabled",p["select"])],selectforeground=[("!disabled",p["select_text"])])
        style.configure("Treeview",background=p["field"],fieldbackground=p["field"],foreground=p["text"])
        style.map("Treeview",background=[("selected",p["select"])],foreground=[("selected",p["select_text"])])
        style.configure("Treeview.Heading",background=p["bg"],foreground=p["title"])
        style.map("Treeview.Heading",background=[("active",p["hover"])])
        style.configure("TScrollbar",background=p["border"],troughcolor=p["trough"],arrowcolor=p["text"])
        style.map("TScrollbar",background=[("active",p["muted"])])
        style.configure("Start.TButton",font=("Segoe UI",10,"bold"),background=p["primary"],foreground="white",padding=(8,6))
        style.map("Start.TButton",background=[("disabled",p["border"]),("pressed",p["primary_pressed"]),("active",p["primary_hover"])],foreground=[("disabled",p["disabled_text"]),("!disabled","white")])
        style.configure("Stop.TButton",font=("Segoe UI",10,"bold"),background=p["stop_bg"],foreground=p["stop_fg"],padding=(8,6))
        style.map("Stop.TButton",background=[("disabled",p["disabled"]),("pressed",p["stop_pressed"]),("active",p["stop_hover"])],foreground=[("disabled",p["disabled_text"])])
        style.configure("Horizontal.TProgressbar",background=p["primary"],troughcolor=p["trough"],thickness=9)
        style.configure("Sash",sashthickness=8,gripcount=1)
        # Classic Tk widgets, including dialogs created after switching.
        for cls in ("Text","Listbox","Entry","Menu"):
            for opt,val in (("background",p["field"]),("foreground",p["text"]),
                            ("selectBackground",p["select"]),("selectForeground",p["select_text"]),
                            ("insertBackground",p["text"]),("activeBackground",p["hover"]),
                            ("activeForeground",p["text"]),("highlightBackground",p["border"])):
                self.root.option_add(f"*{cls}.{opt}",val,80)
        self.root.option_add("*Toplevel.background",p["bg"],80)
        self.root.option_add("*Dialog.background",p["bg"],80)
    def _refresh_theme_choices(self):
        self.theme_box.configure(values=tuple(tr(self,label) for label in THEME_LABELS))
        self.theme_box.current(THEMES.index(self.theme))
    def _change_theme(self,_=None):
        if self.engine.active or self.modal_busy or self.start_confirmation.pending is not None:
            self._refresh_theme_choices();return
        index=self.theme_box.current()
        if not 0<=index<len(THEMES):self._refresh_theme_choices();return
        new=THEMES[index]
        if new==self.theme:return
        old=self.theme
        self.preferences.set_settings({"theme":new})
        try:self.preferences.save()
        except OSError as exc:
            self.preferences.set_settings({"theme":old});self._refresh_theme_choices()
            messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=self.root);return
        self.theme=new;self.palette=theme_palette(new)
        self._setup_style();self._apply_theme_surfaces()
        self._refresh_theme_choices()
    def _apply_theme_surfaces(self):
        p=self.palette
        self.editor.configure(bg=p["field"],fg=p["text"],insertbackground=p["text"],
            selectbackground=p["select"],selectforeground=p["select_text"],
            highlightcolor=p["primary"],highlightbackground=p["border"])
        self.gutter.configure(bg=p["gutter"]);self.pdf_gutter.configure(bg=p["gutter"])
        self.canvas.configure(bg=p["canvas"]);self.canvas.itemconfigure(self.placeholder_id,fill=p["muted"])
        self.settings_canvas.configure(bg=p["bg"])
        self.menu.configure(bg=p["field"],fg=p["text"],activebackground=p["hover"],activeforeground=p["text"])
        self._schedule_gutter();self._schedule_pdf_gutter()
        if hasattr(self,"guide"):self.guide.refresh()
        for flow in self.flows:flow.schedule()
    def _create_widgets(self):
        root=self.root
        heading=ttk.Frame(root,padding=(14,7))
        heading.pack(fill="x")
        self.language_var=tk.StringVar(value="English" if self.language=="en" else "简体中文")
        self.language_box=ttk.Combobox(heading,textvariable=self.language_var,values=("English","简体中文"),state="readonly",width=9)
        self.language_box.pack(side="right",padx=(6,0));self.language_box.bind("<<ComboboxSelected>>",self._change_language)
        self.theme_box=ttk.Combobox(heading,state="readonly",width=13)
        self.theme_box.pack(side="right",padx=(6,0));self.theme_box.bind("<<ComboboxSelected>>",self._change_theme)
        self._refresh_theme_choices()
        self.hotkey_btn=ttk.Button(heading,text="Hotkeys…",command=self.edit_hotkeys)
        self.hotkey_btn.pack(side="right")
        self.guide=GuideUI(self);self.notice=UpdateNotice(self)
        self.guide_btn=ttk.Button(heading,text="User guide",command=self.guide.open)
        self.guide_btn.pack(side="right",padx=(5,0))
        self.updates=UpdateUI(self,heading)
        ttk.Label(heading,text=APP_TITLE,style="Title.TLabel").pack(side="left")
        self.localized_choices=[]
        self.flows=[]
        pane=ttk.Panedwindow(root,orient="horizontal");self.workspace_pane=pane
        pane.pack(fill="both",expand=True,padx=12,pady=(0,8))
        left=ttk.Frame(pane,padding=(0,0,6,0))
        right=ttk.Frame(pane,padding=(6,0,0,0))
        pane.add(left,weight=1)
        pane.add(right,weight=1)
        self.pane_sizer=PaneSizer(pane,self.preferences.settings["split_percent"])
        pdf_heading=ttk.Frame(left);pdf_heading.pack(fill="x",pady=(0,5))
        ttk.Label(pdf_heading,text="PDF preview",style="Section.TLabel").pack(side="left")
        self.open_btn=ttk.Button(pdf_heading,text="Open PDF…",command=self.open_dialog)
        self.open_btn.pack(side="right")
        self.find_btn=ttk.Button(pdf_heading,text="Find…",command=lambda:self.search.toggle())
        self.find_btn.pack(side="right",padx=(0,5))
        toolbar=ttk.Frame(left);toolbar.pack(fill="x",pady=(0,3))
        nav=ttk.Frame(toolbar);zoomtools=ttk.Frame(toolbar)
        self.prev_btn=ttk.Button(nav,text="‹",width=3,command=lambda:self.goto(self.index-1))
        self.prev_btn.pack(side="left",padx=(0,3))
        self.page_var=tk.StringVar(value="1")
        self.page_entry=ttk.Entry(nav,textvariable=self.page_var,width=5,justify="center")
        self.page_entry.pack(side="left")
        self.page_entry.bind("<Return>",self.go_page)
        self.page_total=ttk.Label(nav,text="/ 0")
        self.page_total.pack(side="left",padx=(3,5))
        self.next_btn=ttk.Button(nav,text="›",width=3,command=lambda:self.goto(self.index+1))
        self.next_btn.pack(side="left")
        ttk.Button(zoomtools,text="−",width=3,command=lambda:self.change_zoom(-1)).pack(side="left",padx=(0,2))
        self.zoom_var=tk.StringVar(value=f"{self.zoom}%")
        self.zoom_box=ttk.Combobox(zoomtools,textvariable=self.zoom_var,values=[f"{z}%" for z in ZOOMS],state="readonly",width=6)
        self.zoom_box.pack(side="left")
        self.zoom_box.bind("<<ComboboxSelected>>",lambda _:self.set_zoom(int(self.zoom_var.get().rstrip("%"))))
        ttk.Button(zoomtools,text="+",width=3,command=lambda:self.change_zoom(1)).pack(side="left",padx=(2,0))
        self.flows.append(Flow(toolbar,(nav,zoomtools),gap=14))
        capturebar=ttk.Frame(left);self.capturebar=capturebar;capturebar.pack(fill="x",pady=(0,6))
        modes=ttk.Frame(capturebar);modes.pack(fill="x",pady=(0,4))
        ttk.Label(modes,text="Selection mode").pack(side="left",padx=(0,6))
        self.selection_mode_var=tk.StringVar(value=self.preferences.settings["selection_mode"])
        self.selection_mode_box=ttk.Combobox(modes,state="readonly",width=15)
        self.selection_mode_box.pack(side="left",fill="x",expand=True)
        self.localized_choices.append(LocalChoice(self,self.selection_mode_box,self.selection_mode_var,MODES))
        self.selection_mode_var.trace_add("write",lambda *_:self._selection_mode_changed())
        select_tools=ttk.Frame(capturebar);select_tools.pack(fill="x")
        self.append_var=tk.BooleanVar(value=self.preferences.settings["append"])
        self.append_btn=ttk.Checkbutton(select_tools,text="Append selections",variable=self.append_var)
        self.template_btn=ttk.Button(select_tools,text="Templates…",command=self.edit_templates)
        self.loupe_var=tk.BooleanVar(value=self.preferences.settings["auto_loupe"])
        self.loupe_check=ttk.Checkbutton(select_tools,text="Auto Magnifier (or hold Alt)",variable=self.loupe_var,command=lambda:self.loupe.hide())
        self.flows.append(Flow(select_tools,(self.append_btn,self.template_btn,self.loupe_check)))
        page_tools=ttk.Frame(capturebar);page_tools.pack(fill="x")
        self.next_capture_btn=ttk.Button(page_tools,text="Append next page",command=self.append_next_page)
        self.batch_btn=ttk.Button(page_tools,text="Apply selection to pages…",command=self.batch_apply)
        self.flows.append(Flow(page_tools,(self.next_capture_btn,self.batch_btn)))
        prev_frame=ttk.Frame(left); prev_frame.pack(fill="both",expand=True)
        prev_frame.rowconfigure(0,weight=1); prev_frame.columnconfigure(1,weight=1)
        self.pdf_gutter=tk.Canvas(prev_frame,width=38,bg="#e7eef4",highlightthickness=0,takefocus=False)
        self.pdf_gutter.grid(row=0,column=0,sticky="ns")
        self.canvas=tk.Canvas(prev_frame,bg="#dce5ed",highlightthickness=0,cursor="crosshair")
        self.canvas.grid(row=0,column=1,sticky="nsew")
        ys=ttk.Scrollbar(prev_frame,orient="vertical",command=self.canvas.yview); ys.grid(row=0,column=2,sticky="ns")
        xs=ttk.Scrollbar(prev_frame,orient="horizontal",command=self.canvas.xview); xs.grid(row=1,column=1,sticky="ew")
        def pdf_yscroll(first,last):
            changed=tuple(map(float,ys.get()))!=tuple(map(float,(first,last)))
            ys.set(first,last);self._schedule_pdf_gutter()
            if changed and hasattr(self,"loupe"):self.loupe.hide()
        def pdf_xscroll(first,last):
            changed=tuple(map(float,xs.get()))!=tuple(map(float,(first,last)))
            xs.set(first,last)
            if changed and hasattr(self,"loupe"):self.loupe.hide()
        self.canvas.configure(xscrollcommand=pdf_xscroll,yscrollcommand=pdf_yscroll)
        self.canvas.bind("<Configure>",lambda _:self._schedule_pdf_gutter(),add="+")
        self.pdf_gutter.bind("<MouseWheel>",lambda e:self._wheel(e,False))
        self.pdf_gutter.bind("<Button-4>",lambda e:self.canvas.yview_scroll(-3,"units"))
        self.pdf_gutter.bind("<Button-5>",lambda e:self.canvas.yview_scroll(3,"units"))
        self.placeholder_id=self.canvas.create_text(32,36,text="Open or drop a PDF file here.",anchor="nw",fill="#374151",font=("Segoe UI",13))
        self.loupe=Loupe(self);self.search=PDFSearch(self,left)
        self.canvas.bind("<ButtonPress-1>",self.select_begin)
        self.canvas.bind("<B1-Motion>",self.select_move)
        self.canvas.bind("<ButtonRelease-1>",self.select_end)
        self.canvas.bind("<Motion>",self.smart_motion)
        self.root.bind("<Escape>",self.cancel_smart_gesture,add="+")
        self.root.bind("<Control-f>",self._find_shortcut,add="+")
        self.canvas.bind("<MouseWheel>",lambda e:self._wheel(e,False))
        self.canvas.bind("<Shift-MouseWheel>",lambda e:self._wheel(e,True))
        self.canvas.bind("<Button-4>",lambda e:self.canvas.yview_scroll(-3,"units"))
        self.canvas.bind("<Button-5>",lambda e:self.canvas.yview_scroll(3,"units"))
        leftfooter=ttk.Frame(left); leftfooter.pack(fill="x",pady=(7,0))
        self.pdf_status_source="No document • Drag a rectangle over a text column"
        self.pdf_status=tk.StringVar(value=self.pdf_status_source)
        self.pdf_status_label=ttk.Label(leftfooter,textvariable=self.pdf_status,style="Subtitle.TLabel",wraplength=250)
        self.pdf_status_label.pack(side="left",fill="x",expand=True)
        leftfooter.bind("<Configure>",lambda e:self.pdf_status_label.configure(wraplength=max(95,e.width-self.copy_selection_btn.winfo_reqwidth()-10)))
        self.copy_selection_btn=ttk.Button(leftfooter,text="Copy selection",command=self.copy_selection)
        self.copy_selection_btn.pack(side="right")

        right.columnconfigure(0,weight=1)
        right.rowconfigure(1,weight=3,minsize=62)
        right.rowconfigure(4,weight=2,minsize=96)
        textbar=ttk.Frame(right); textbar.grid(row=0,column=0,sticky="ew",pady=(0,5))
        textheading=ttk.Frame(textbar);textheading.pack(fill="x")
        input_title=ttk.Label(textheading,text="Input text",style="Section.TLabel")
        year_group=ttk.Frame(textheading)
        self.year_btn=ttk.Button(year_group,text="Add year…",command=self.complete_years)
        self.year_btn.pack(side="left",padx=(0,4))
        self.auto_year_var=tk.BooleanVar(value=self.preferences.settings["auto_year"])
        self.auto_year_check=ttk.Checkbutton(year_group,text="Auto year",variable=self.auto_year_var,command=self._toggle_auto_year)
        self.auto_year_check.pack(side="left")
        self.number_btn=ttk.Button(textheading,text="Generate numbers…",command=self.generate_numbers)
        self.flows.append(Flow(textheading,(input_title,year_group,self.number_btn),gap=4))
        self.auto_year_notice=""
        texttools=ttk.Frame(textbar);texttools.pack(fill="x",pady=(3,0))
        self.undo_btn=ttk.Button(texttools,text="Undo",width=5,style="Tool.TButton",command=self.undo_input)
        self.review_btn=ttk.Button(texttools,text="Review",width=7,style="Tool.TButton",command=self.open_review)
        all_btn=ttk.Button(texttools,text="Select all",width=8,style="Tool.TButton",command=self.select_all)
        copy_btn=ttk.Button(texttools,text="Copy",width=5,style="Tool.TButton",command=self.copy_all)
        self.clear_btn=ttk.Button(texttools,text="Clear",width=5,style="Tool.TButton",command=lambda:self.replace_text(""))
        self.flows.append(Flow(texttools,(self.review_btn,self.undo_btn,all_btn,copy_btn,self.clear_btn),gap=4))
        text_frame=ttk.Frame(right); text_frame.grid(row=1,column=0,sticky="nsew")
        text_frame.rowconfigure(0,weight=1); text_frame.columnconfigure(1,weight=1)
        self.editor=tk.Text(text_frame,width=15,height=5,wrap="none",font=("Consolas",11),undo=True,bg="#ffffff",fg="#1f2937",insertbackground="#111827",selectbackground="#cfe5fa",selectforeground="#102a43",padx=8,pady=6,relief="flat",borderwidth=0,highlightthickness=1,highlightcolor="#0d9488",highlightbackground="#cbd5e1")
        self.gutter=tk.Canvas(text_frame,width=48,bg="#e7eef4",highlightthickness=0)
        self.gutter.grid(row=0,column=0,sticky="ns")
        self.editor.grid(row=0,column=1,sticky="nsew")
        ty=ttk.Scrollbar(text_frame,orient="vertical",command=self.editor.yview); ty.grid(row=0,column=2,sticky="ns")
        tx=ttk.Scrollbar(text_frame,orient="horizontal",command=self.editor.xview); tx.grid(row=1,column=1,sticky="ew")
        def yscroll(first,last):
            ty.set(first,last)
            self._schedule_gutter()
        self.editor.configure(yscrollcommand=yscroll,xscrollcommand=tx.set)
        self.editor.bind("<Configure>",lambda e:self._schedule_gutter(),add="+")
        self.gutter.bind("<Button-1>",self._gutter_source_click)
        self.gutter.bind("<MouseWheel>",lambda e:self.editor.yview_scroll(-3 if e.delta>0 else 3,"units"))
        self.gutter.bind("<Button-4>",lambda e:self.editor.yview_scroll(-3,"units"))
        self.gutter.bind("<Button-5>",lambda e:self.editor.yview_scroll(3,"units"))
        self.editor.bind("<<Modified>>",self._text_changed)
        self.editor.bind("<<Paste>>",self._paste_new_batch,add="+")
        self.editor.bind("<Control-a>",lambda _:self.select_all())
        self.editor.bind("<Button-3>",self._editor_menu)
        self.menu=tk.Menu(root,tearoff=False)
        for label,event in [("Cut","<<Cut>>"),("Copy","<<Copy>>"),("Paste","<<Paste>>")]:
            self.menu.add_command(label=label,command=lambda ev=event:self.editor.event_generate(ev))
        self.menu.add_separator(); self.menu.add_command(label="Select all",command=self.select_all)
        self.line_var=tk.StringVar(value="0 rows")
        linebar=ttk.Frame(right);linebar.grid(row=2,column=0,sticky="ew",pady=(4,5))
        self.row_count_label=ttk.Label(linebar,textvariable=self.line_var,style="Section.TLabel")
        self.row_count_label.pack(side="left",anchor="n",padx=(0,8))
        self.run_legend=tk.StringVar(value="")
        self.legend_label=ttk.Label(linebar,textvariable=self.run_legend,style="Subtitle.TLabel",wraplength=350)
        self.legend_label.pack(side="left",anchor="w",fill="x",expand=True)
        linebar.bind("<Configure>",lambda e:self.legend_label.configure(wraplength=max(80,e.width-self.row_count_label.winfo_reqwidth()-12)))
        primary=ttk.Labelframe(right,text="Input settings",padding=(7,4));primary.grid(row=3,column=0,sticky="ew",pady=(0,5))
        self.primary_settings=primary
        primary.columnconfigure(0,weight=1);primary.columnconfigure(1,weight=1)
        settings=ttk.Frame(right);settings.grid(row=4,column=0,sticky="nsew")
        settings.columnconfigure(0,weight=1);settings.rowconfigure(1,weight=1,minsize=58)
        setting_heading=ttk.Frame(settings);setting_heading.grid(row=0,column=0,columnspan=2,sticky="ew",pady=(0,3))
        ttk.Label(setting_heading,text="Timing & range",style="Section.TLabel").pack(side="left")
        self.advanced_var=tk.BooleanVar(value=self.preferences.settings["advanced_open"])
        self.advanced_label=tk.StringVar()
        self.advanced_btn=ttk.Button(setting_heading,textvariable=self.advanced_label,command=self._toggle_advanced)
        self.advanced_btn.pack(side="right")
        background=ttk.Style(root).lookup("TFrame","background") or "#f0f0f0"
        self.settings_canvas=tk.Canvas(settings,height=145,width=1,highlightthickness=0,bg=background)
        self.settings_canvas.grid(row=1,column=0,sticky="nsew")
        settings_y=ttk.Scrollbar(settings,orient="vertical",command=self.settings_canvas.yview)
        settings_x=ttk.Scrollbar(settings,orient="horizontal",command=self.settings_canvas.xview)
        settings_y.grid(row=1,column=1,sticky="ns")
        settings_x.grid(row=2,column=0,sticky="ew")
        self.settings_canvas.configure(yscrollcommand=settings_y.set,xscrollcommand=settings_x.set)
        options=ttk.Frame(self.settings_canvas,padding=(4,2))
        self.settings_options=options
        self.settings_window=self.settings_canvas.create_window(0,0,anchor="nw",window=options)
        def resize_settings(_=None):
            width=max(self.settings_canvas.winfo_width(),options.winfo_reqwidth())
            if options.winfo_reqwidth()>self.settings_canvas.winfo_width()+2:
                settings_x.grid()
            else:
                settings_x.grid_remove()
                self.settings_canvas.xview_moveto(0)
            if abs(float(self.settings_canvas.itemcget(self.settings_window,"width") or 0)-width)>0.5:
                self.settings_canvas.itemconfigure(self.settings_window,width=width)
            bbox=self.settings_canvas.bbox(self.settings_window)
            if bbox:self.settings_canvas.configure(scrollregion=bbox)
        self.settings_canvas.bind("<Configure>",resize_settings)
        options.bind("<Configure>",resize_settings)
        self.key_var=tk.StringVar(value=self.preferences.settings["row_action"])
        self.mode_var=tk.StringVar(value=str(self.preferences.settings["mode"]))
        self.char_var=tk.StringVar(value=str(self.preferences.settings["char_ms"]))
        self.delay_var=tk.StringVar(value=str(self.preferences.settings["line_ms"]))
        self.action_var=tk.StringVar(value=str(self.preferences.settings["action_ms"]))
        self.pre_var=tk.StringVar(value=str(self.preferences.settings["pre_ms"]))
        self.sequence_var=tk.StringVar(value=", ".join(self.preferences.custom_sequence))
        self.sequence_display=tk.StringVar(value=self.sequence_var.get())
        self.sequence_var.trace_add("write",lambda *_:self._update_sequence_display())
        self.end_var=tk.StringVar(value="0")
        self.count_var=tk.StringVar(value=str(self.preferences.settings["countdown"]))
        self.start_var=tk.StringVar(value="1")
        self.last_var=tk.BooleanVar(value=self.preferences.settings["last_key"])
        self.blank_var=tk.BooleanVar(value=self.preferences.settings["ignore_blank"])
        self.trim_var=tk.BooleanVar(value=self.preferences.settings["trim"])
        self.auto_date_var=tk.BooleanVar(value=self.preferences.settings["auto_date"])
        self.date_confirm_var=tk.BooleanVar(value=self.preferences.settings["double_start"])
        self.setting_widgets=[(self.hotkey_btn,"normal"),(self.find_btn,"normal"),(self.loupe_check,"normal"),(self.guide_btn,"normal"),(self.append_btn,"normal"),(self.batch_btn,"normal"),(self.next_capture_btn,"normal"),(self.review_btn,"normal"),(self.number_btn,"normal"),(self.year_btn,"normal"),(self.auto_year_check,"normal"),(self.undo_btn,"normal"),(self.template_btn,"normal"),(self.language_box,"readonly"),(self.theme_box,"readonly"),(self.selection_mode_box,"readonly"),(self.advanced_btn,"normal")]
        def combo(parent,row,col,label,var,vals,width=12):
            field=ttk.Frame(parent);field.grid(row=row,column=col,sticky="ew",padx=(0,5))
            ttk.Label(field,text=label,style="Subtitle.TLabel").pack(side="left",anchor="w",padx=(0,3))
            widget=ttk.Combobox(field,state="readonly",textvariable=var,values=vals,width=width)
            widget.pack(side="left",fill="x",expand=True,pady=(1,2))
            self.setting_widgets.append((widget,"readonly"))
            self.localized_choices.append(LocalChoice(self,widget,var,vals))
            return widget
        def spin(parent,row,col,label,var,lo,hi):
            field=ttk.Frame(parent);field.grid(row=row,column=col,sticky="ew",padx=(0,6),pady=(0,3))
            ttk.Label(field,text=label,style="Subtitle.TLabel").pack(anchor="w")
            w=ttk.Spinbox(field,textvariable=var,from_=lo,to=hi,width=7)
            w.pack(fill="x",expand=True,pady=(1,0))
            self.setting_widgets.append((w,"normal"))
            return w
        self.row_action_box=combo(primary,0,0,"Row action",self.key_var,DISPLAY_KEYS,11)
        self.row_action_box.bind("<<ComboboxSelected>>",self._row_action_selected,add="+")
        self.mode_box=combo(primary,0,1,"Mode",self.mode_var,("Automatic","Manual"),9)
        self.seq_label=ttk.Label(primary,text="Custom keys",style="Subtitle.TLabel")
        self.seq_label.grid(row=1,column=0,columnspan=2,sticky="w",pady=(2,0))
        self.seq_entry=ttk.Entry(primary,textvariable=self.sequence_display,state="readonly",width=10)
        self.seq_entry.grid(row=2,column=0,sticky="ew",pady=(1,0),padx=(0,4))
        self.seq_edit_btn=ttk.Button(primary,text="Edit sequence…",command=self.edit_sequence)
        self.seq_edit_btn.grid(row=2,column=1,sticky="ew",pady=(1,0))
        self.key_var.trace_add("write",lambda *_:self._sequence_visibility())
        self._sequence_visibility()
        options.columnconfigure(0,weight=1);options.columnconfigure(1,weight=1)
        spin(options,0,0,"Char delay (ms)",self.char_var,0,1000)
        spin(options,0,1,"Row delay (ms)",self.delay_var,0,5000)
        spin(options,1,0,"Start row",self.start_var,1,1000000)
        spin(options,1,1,"End row (0=all)",self.end_var,0,1000000)
        spin(options,2,0,"Countdown (s)",self.count_var,0,10)
        self.advanced_frame=ttk.Labelframe(options,text="Advanced settings",padding=(6,4))
        self.advanced_frame.grid(row=5,column=0,columnspan=2,sticky="ew",pady=(3,4))
        self.advanced_frame.columnconfigure(0,weight=1);self.advanced_frame.columnconfigure(1,weight=1)
        spin(self.advanced_frame,0,0,"Key gap (ms)",self.action_var,0,5000)
        spin(self.advanced_frame,0,1,"Before row (ms)",self.pre_var,0,5000)
        for row,var,label in [(1,self.last_var,"Apply row action after final row"),(2,self.blank_var,"Ignore blank rows"),(3,self.trim_var,"Trim leading and trailing whitespace")]:
            widget=ttk.Checkbutton(self.advanced_frame,text=label,variable=var)
            widget.grid(row=row,column=0,columnspan=2,sticky="w",pady=1)
            self.setting_widgets.append((widget,"normal"))
        self.auto_date_check=ttk.Checkbutton(options,text="Auto Double Enter for date rows",variable=self.auto_date_var,command=self._toggle_date_suggestion)
        self.auto_date_check.grid(row=3,column=0,columnspan=2,sticky="w",pady=1)
        self.setting_widgets.append((self.auto_date_check,"normal"))
        self.date_confirm_check=ttk.Checkbutton(options,text="Confirm start with two hotkey presses",variable=self.date_confirm_var,command=self._cancel_date_prompt)
        self.date_confirm_check.grid(row=4,column=0,columnspan=2,sticky="w",pady=1)
        self._sync_date_checkbox()
        self._refresh_advanced()
        def scroll_settings(e):
            delta=-3 if getattr(e,"num",0)==4 or getattr(e,"delta",0)>0 else 3
            self.settings_canvas.yview_scroll(delta,"units")
            return "break"
        def reveal(e):
            widget=e.widget;canvas=self.settings_canvas
            if not widget.winfo_exists():return
            for axis in ("x","y"):
                local=(widget.winfo_rootx()-options.winfo_rootx()) if axis=="x" else (widget.winfo_rooty()-options.winfo_rooty())
                length=widget.winfo_width() if axis=="x" else widget.winfo_height()
                visible=canvas.canvasx(0) if axis=="x" else canvas.canvasy(0)
                extent=canvas.winfo_width() if axis=="x" else canvas.winfo_height()
                total=max(1,options.winfo_width() if axis=="x" else options.winfo_height())
                target=local if local<visible else local+length-extent if local+length>visible+extent else None
                if target is not None:
                    (canvas.xview_moveto if axis=="x" else canvas.yview_moveto)(max(0,target/total))
        def bind_settings(widget):
            for event in ("<MouseWheel>","<Button-4>","<Button-5>"):widget.bind(event,scroll_settings,add="+")
            widget.bind("<FocusIn>",reveal,add="+")
            for child in widget.winfo_children():bind_settings(child)
        bind_settings(options)
        for event in ("<MouseWheel>","<Button-4>","<Button-5>"):self.settings_canvas.bind(event,scroll_settings,add="+")
        footer=ttk.Frame(right);self.footer=footer;footer.grid(row=5,column=0,sticky="ew",pady=(4,0))
        self.action_summary=tk.StringVar()
        summary_bar=ttk.Frame(footer);summary_bar.pack(fill="x")
        self.action_summary_label=ttk.Label(summary_bar,textvariable=self.action_summary,style="Subtitle.TLabel",wraplength=220)
        self.action_summary_label.pack(side="left",anchor="w",fill="x",expand=True)
        self.progress=ttk.Progressbar(summary_bar,mode="determinate",maximum=1,length=94)
        self.progress.pack(side="right",padx=(7,0))
        summary_bar.bind("<Configure>",lambda e:self.action_summary_label.configure(wraplength=max(100,e.width-107)))
        self.key_var.trace_add("write",lambda *_:self._refresh_action_summary())
        self.mode_var.trace_add("write",lambda *_:self._refresh_action_summary())
        for var in (self.blank_var,self.trim_var,self.last_var):var.trace_add("write",lambda *_:self._refresh_action_summary())
        self._refresh_action_summary()
        actions=ttk.Frame(footer); actions.pack(fill="x",pady=(2,3))
        self.start_btn=ttk.Button(actions,text="Start  F8",command=self.start_button,style="Start.TButton")
        self.stop_btn=ttk.Button(actions,text="Stop  F10",command=self.stop_button,style="Stop.TButton")
        for w in (self.start_btn,self.stop_btn): w.pack(side="left",fill="x",expand=True,padx=(0,5))
        status=ttk.Frame(root,padding=(12,3))
        self.status_var=tk.StringVar(value="Ready")
        self.progress_var=tk.StringVar(value="Row 0 / 0")
        ttk.Label(status,textvariable=self.progress_var).pack(side="right")
        self.status_label=ttk.Label(status,textvariable=self.status_var,style="State.TLabel",wraplength=430)
        self.status_label.pack(side="left",fill="x",expand=True)
        self.help_var=tk.StringVar(value="F8 Start / Next   •   F10 Stop   •   Review synthetic data first")
        # Allocate fixed header and status before the expandable pane at small sizes.
        pane.pack_forget()
        ttk.Label(root,textvariable=self.help_var,padding=(12,0,12,5),style="Subtitle.TLabel",wraplength=800).pack(side="bottom",fill="x")
        status.pack(side="bottom",fill="x")
        pane.pack(fill="both",expand=True,padx=12,pady=(0,8))
        self._update_hotkey_labels()
        self._schedule_gutter()
    def _refresh_advanced(self):
        if self.advanced_var.get():
            self.advanced_frame.grid()
            self.advanced_label.set(tr(self,"Hide advanced"))
        else:
            self.advanced_frame.grid_remove()
            self.advanced_label.set(tr(self,"Advanced settings…"))
    def _toggle_advanced(self):
        if self.engine.active or self.modal_busy:return
        self.advanced_var.set(not self.advanced_var.get())
        self._refresh_advanced()
        if self.advanced_var.get():
            self.root.update_idletasks()
            self.settings_canvas.yview_moveto(1)
        else:self.settings_canvas.yview_moveto(0)
    def _refresh_action_summary(self):
        if hasattr(self,"action_summary"):
            labels=[self.key_var.get(),self.mode_var.get()]
            if self.blank_var.get():labels.append("Ignore blank rows")
            if self.trim_var.get():labels.append("Trim spaces")
            if not self.last_var.get():labels.append("No final action")
            self.action_summary.set("  ·  ".join(tr(self,label) for label in labels))
    def _set_pdf_status(self,text):
        self.pdf_status_source=text
        self.pdf_status.set(tr(self,text))
        warning=any(marker in text.lower() for marker in ("review selection edge","check selection edge","need edge review"))
        self.pdf_status_label.configure(style="EdgeWarning.TLabel" if warning else "Subtitle.TLabel")
    def _selection_feedback(self,count,rect,smart):
        warning=self.view and self.view.edge_warning_count(rect,smart)
        detail=("Review selection edge" if count else "No text in this rectangle; check selection edge") if warning else (
            "Review extracted values on the right" if count else "No text in this rectangle; existing input retained")
        self._set_pdf_status(f"Selection: {count} rows • "+detail)

    def _update_sequence_display(self):
        self.sequence_display.set(" → ".join(tr(self,key.strip()) for key in self.sequence_var.get().split(",")))
    def _apply_language(self):
        for widget,text in self._static_labels:
            if widget.winfo_exists():widget.configure(text=tr(self,text))
        if self.doc:self.page_total.configure(text=f"/ {len(self.doc)}")
        self._refresh_theme_choices()
        self.search.refresh();self.guide.refresh()
        for choice in self.localized_choices:choice.refresh()
        for flow in self.flows:flow.schedule()
        self.updates.refresh()
        self._refresh_advanced()
        self._refresh_action_summary()
        self._update_sequence_display()
        for index,label in ((0,"Cut"),(1,"Copy"),(2,"Paste"),(4,"Select all")):
            self.menu.entryconfigure(index,label=tr(self,label))
        if not self.doc:self.canvas.itemconfigure(self.placeholder_id,text=tr(self,"Open or drop a PDF file here."))
        self.pdf_status.set(tr(self,self.pdf_status_source))
        self.line_var.set(tr(self,f"{self.raw_total} rows"))
        self._update_hotkey_labels()
    def _change_language(self,_=None):
        if self.engine.active or self.modal_busy:return
        new="zh" if self.language_var.get()=="简体中文" else "en"
        if new==self.language:return
        old=self.language
        self.preferences.language=new
        try:self.preferences.save()
        except OSError as exc:
            self.preferences.language=old;self.language_var.set("English" if old=="en" else "简体中文")
            messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=self.root);return
        self.language=new
        self._apply_language()
        self._refresh_status()
    def _sequence_visibility(self):
        if self.key_var.get()=="Custom":
            self.seq_label.grid();self.seq_entry.grid();self.seq_edit_btn.grid()
            self.seq_entry.configure(state="disabled" if self.engine.active else "readonly")
            self.seq_edit_btn.configure(state="disabled" if self.engine.active else "normal")
        else:
            self.seq_label.grid_remove();self.seq_entry.grid_remove();self.seq_edit_btn.grid_remove()
    def _update_hotkey_labels(self):
        start,stop=self.preferences.hotkeys
        self.start_btn.configure(text=tr(self,f"Start  {start}"))
        self.stop_btn.configure(text=tr(self,f"Stop  {stop}"))
        msg=tr(self,f"{start} Start / Next   •   {stop} Stop")
        if self.hotkeys.errors:msg+=" • "+" | ".join(tr(self,e) for e in self.hotkeys.errors)
        if not self.dnd:msg+=" • "+tr(self,"Drag-and-drop unavailable; use Open PDF")
        if sys.platform!="win32":msg=tr(self,"Preview only on this OS — Windows is required for keyboard input and hotkeys.")
        self.help_var.set(msg)
    def _schedule_gutter(self):
        if not self.closing and self.gutter_pending is None:
            def redraw():
                self.gutter_pending=None
                if not self.closing:self._redraw_gutter()
            self.gutter_pending=self.root.after_idle(redraw)
    def _cancel_gutter(self):
        if self.gutter_pending is not None:
            try:self.root.after_cancel(self.gutter_pending)
            except tk.TclError:pass
            self.gutter_pending=None
    def _gutter_source_click(self,event):
        if self.engine.active or self.modal_busy:return
        line=int(self.editor.index(f"@0,{event.y}").split(".")[0])
        info=self.editor.dlineinfo(f"{line}.0")
        if info and info[1]<=event.y<info[1]+info[3]:
            self.locate_source_row(line)
        return "break"
    def locate_source_row(self,line):
        if self.engine.active or self.modal_busy:return False
        location=self.source_map.lookup(self.text_value(),line)
        if not location or not self.doc or not 0<=location.page<len(self.doc):
            self._clear_source_location()
            self._set_pdf_status("No verified PDF source for this row")
            return False
        if self.index!=location.page:
            self.goto(location.page)
            if self.index!=location.page:return False
        self.source_focus=location
        self.source_row=line
        self._schedule_gutter()
        self._draw_source_location()
        x,y=self._canvas_xy(((location.rect[0]+location.rect[2])/2,(location.rect[1]+location.rect[3])/2))
        w,h=self.image_size
        self.canvas.xview_moveto(max(0,(x-self.canvas.winfo_width()/2)/(w+2*MARGIN)))
        self.canvas.yview_moveto(max(0,(y-self.canvas.winfo_height()/2)/(h+2*MARGIN)))
        self._set_pdf_status(f"Source: page {location.page+1} • input row {line}")
        return True
    def _draw_source_location(self):
        self.canvas.delete("source-location")
        loc=self.source_focus
        if loc is not None and loc.page==self.index and self.view:
            l,t=self._canvas_xy(loc.rect[:2]);r,b=self._canvas_xy(loc.rect[2:])
            self.canvas.create_rectangle(l-2,t-2,r+2,b+2,outline="#d97706",width=3,tags=("source-location",))
    def _clear_source_location(self):
        self.source_focus=None
        self.source_row=None
        self._schedule_gutter()
        self.canvas.delete("source-location")
    def _reset_run_marks(self):
        # Prior send marks must never describe a different editor buffer.
        if not self.engine.active and self.engine.records:
            self.engine.records=[]
            self.engine.row_index=self.engine.char_index=self.engine.action_index=0
            self.engine.send_attempted=False
            self.engine.state=self.engine.message="Ready"
    def _auto_date_batch(self,text):
        if not self.auto_year_var.get():return text,0
        year=self.preferences.settings["date_year"] or str(date.today().year)
        return auto_complete_date_years(text,year,self.preferences.settings["date_year_position"])
    def _replace_auto_batch(self,raw,prepared,count,new_batch,links=None):
        # Treat automatic completion as a separate undo step. No event loop runs
        # between raw capture and the final transformed text.
        if count:
            self.replace_text(raw,new_batch=new_batch,source_links=links)
            self.replace_text(prepared,new_batch=False,source_links=links)
            self.auto_year_notice=f"Auto-completed {count} date rows · Undo removes added years"
            self.run_legend.set(tr(self,self.auto_year_notice))
        else:
            self.replace_text(prepared,new_batch=new_batch,source_links=links)
    def _source_capture(self,text,locations,append):
        current=self.text_value()
        prepared,count=self._auto_date_batch(text)
        self.source_map.capture(current,prepared,locations,append)
        raw=current+"\n"+text if append and current else text
        self._replace_auto_batch(raw,self.source_map.text,count,not append,self.source_map.locations)
        return prepared
    def _page_locations(self,locations,page=None):
        return tuple(SourceLocation(self.index if page is None else page,rect) for rect in locations)
    def _redraw_gutter(self):
        if not self.editor.winfo_exists():return
        self.gutter.delete("all")
        width=max(48, 13+len(str(max(1,self.raw_total)))*9)
        if int(float(self.gutter.cget("width")))!=width:self.gutter.configure(width=width)
        line=int(self.editor.index("@0,0").split(".")[0])
        end=int(self.editor.index("end-1c").split(".")[0])
        p=self.palette
        completed,current,uncertain=self.engine.row_marks()
        completed=set(completed)
        if self.raw_total==0:return
        while line<=end:
            info=self.editor.dlineinfo(f"{line}.0")
            if info is None:break
            y=info[1]+info[3]/2
            color=(p["partial_bg"] if line==uncertain else p["next_bg"] if line==current else p["done_bg"] if line in completed else "")
            if color:
                self.gutter.create_rectangle(0,info[1],width,info[1]+info[3],fill=color,outline="",tags=("run-mark",))
            if line==self.source_row:
                self.gutter.create_rectangle(1,info[1]+1,width-1,info[1]+info[3]-1,outline=p["orange"],width=2,tags=("source-row",))
            fg=p["amber"] if line==uncertain or line==self.source_row else p["blue"] if line==current else p["success"] if line in completed else p["muted"]
            self.gutter.create_text(width-7,y,text=str(line),anchor="e",font=("Consolas",10,"bold" if color or line==self.source_row else "normal"),fill=fg)
            if line==uncertain:
                self.gutter.create_text(7,y,text="!",anchor="w",fill=p["amber"],font=("Consolas",10,"bold"))
            elif line in completed:
                self.gutter.create_text(7,y,text="✓",anchor="w",fill=p["success"],font=("Segoe UI",9))
            line+=1
    def append_next_page(self):
        if (self.engine.active or self.modal_busy or not self.doc or not self.selection
            or not self.selected_text or self.drag_start is not None
            or self.smart_first is not None or self.smart_edit is not None):
            self._set_pdf_status("Select a committed rectangle first")
            return False
        index=self.index+1
        if index>=len(self.doc):
            self._set_pdf_status("Already at the last PDF page")
            return False
        if self._smart_mode() and index in self.smart_regions:
            self._set_pdf_status("Next page already has a smart selection; review it first")
            return False
        rect=self.selection
        session=None
        try:
            session=BatchSession(self.path,rect,(self.view.width,self.view.height),smart=self._smart_mode())
            result=session.read_page(index)
        except Exception as exc:
            self._set_pdf_status(str(exc));return False
        finally:
            if session:session.close()
        if not result.text:
            self._set_pdf_status(result.status);return False
        self.goto(index)
        if self.index!=index:return False
        self.selection=rect;self.selected_text=result.text
        previous=self.text_value()
        prepared=self._source_capture(result.text,self._page_locations(result.locations),True)
        if self._smart_mode():self.smart_regions[index]=(rect,Capture.create(previous,prepared,True),result.text)
        self._draw_selection()
        detail="Review selection edge" if result.status=="Review selection edge" else "Review extracted values on the right"
        self._set_pdf_status(f"Appended page {index+1}: {result.rows} rows • "+detail)
        return True
    def batch_apply(self):
        if self.engine.active or self.modal_busy or self.smart_first is not None or self.smart_edit is not None or not self.doc or not self.selection:
            self._set_pdf_status("Select a rectangle before applying it to pages")
            return
        self.modal_busy=True
        session=None
        try:
            start=min(self.index+2,len(self.doc))
            default=f"{start}-{len(self.doc)}"
            value=simpledialog.askstring(APP_TITLE,tr(self,f"Apply this rectangle to pages (1–{len(self.doc)}). Use 1-5,8. Review each page before applying."),initialvalue=default,parent=self.root)
            if value is None:return
            indices=parse_page_range(value,len(self.doc))
            session=BatchSession(self.path,self.selection,(self.view.width,self.view.height),smart=self._smart_mode())
            details=[];chosen=set();accept=False;pending=None
            w=tk.Toplevel(self.root);w.title(tr(self,"Batch capture — review before applying"));w.geometry("800x480")
            w.transient(self.root);w.grab_set()
            status=tk.StringVar(value=tr(self,f"Reading 0 of {len(indices)} pages"))
            ttk.Label(w,textvariable=status,padding=10,style="Section.TLabel").pack(fill="x")
            bar=ttk.Progressbar(w,maximum=len(indices),mode="determinate")
            bar.pack(fill="x",padx=10,pady=3)
            ttk.Label(w,text="Review page counts and previews. Select only the desired rows of this page list; skipped pages never contribute text.",padding=8,wraplength=750).pack(fill="x")
            table=ttk.Frame(w,padding=(10,0,10,0));table.pack(fill="both",expand=True)
            table.columnconfigure(0,weight=1);table.rowconfigure(0,weight=1)
            tree=ttk.Treeview(table,columns=("page","rows","status","preview"),show="headings",selectmode="extended")
            for col,label,width in (("page","Page",60),("rows","Rows",60),("status","Status",205),("preview","First / last value",350)):
                tree.heading(col,text=tr(self,label));tree.column(col,width=width,stretch=col=="preview")
            tree.grid(row=0,column=0,sticky="nsew")
            sc=ttk.Scrollbar(table,orient="vertical",command=tree.yview);sc.grid(row=0,column=1,sticky="ns")
            tree.configure(yscrollcommand=sc.set)
            controls=ttk.Frame(w,padding=8);controls.pack(fill="x")
            def cancel():
                nonlocal pending
                if pending is not None:
                    try:w.after_cancel(pending)
                    except tk.TclError:pass
                    pending=None
                w.destroy()
            def select_valid():
                tree.selection_set([str(page.page) for page in details if page.text])
            def apply():
                nonlocal accept,chosen
                chosen={int(i) for i in tree.selection()}
                if not BatchResult(details).selected_text(chosen):
                    status.set(tr(self,"Select at least one successful page."))
                    return
                accept=True;w.destroy()
            ttk.Button(controls,text="Cancel",command=cancel).pack(side="right")
            apply_btn=ttk.Button(controls,text="Apply selected pages",command=apply,state="disabled")
            apply_btn.pack(side="right",padx=5)
            all_btn=ttk.Button(controls,text="Select valid pages",command=select_valid,state="disabled")
            all_btn.pack(side="left")
            ttk.Button(controls,text="Deselect all",command=lambda:tree.selection_remove(tree.selection())).pack(side="left",padx=5)
            def step():
                nonlocal pending
                pending=None
                if not w.winfo_exists():return
                if len(details)==len(indices):
                    valid=sum(bool(page.text) for page in details)
                    status.set(tr(self,f"Ready: {valid} selectable pages; {len(details)-valid} skipped. Review before applying."))
                    if valid:
                        select_valid();apply_btn.configure(state="normal");all_btn.configure(state="normal")
                    return
                index=indices[len(details)]
                try: page=session.read_page(index)
                except Exception as exc:page=BatchPage(index+1,"",f"Read error ({type(exc).__name__}) — skipped")
                details.append(page)
                preview=""
                if page.text:
                    lines=page.text.split("\n")
                    preview=lines[0][:80]+(" … "+lines[-1][:80] if len(lines)>1 else "")
                tree.insert("","end",iid=str(page.page),values=(page.page,page.rows,tr(self,page.status),preview))
                bar.configure(value=len(details))
                status.set(tr(self,f"Reading {len(details)} of {len(indices)} pages"))
                pending=w.after(1,step)
            w.protocol("WM_DELETE_WINDOW",cancel)
            pending=w.after(1,step)
            translate_tree(self,w)
            self.root.wait_window(w)
            if accept:
                result=BatchResult(details);text=result.selected_text(chosen)
                locations=tuple(loc for page in details if page.page in chosen and page.text
                                for loc in self._page_locations(page.locations,page.page-1))
                self._source_capture(text,locations,self.append_var.get())
                warnings=sum(p.page in chosen and p.status=="Review selection edge" for p in details)
                if warnings:self._set_pdf_status(f"Batch: {warnings} pages need edge review")
                else:self._set_pdf_status(f"Batch: {len(text.splitlines())} rows from {sum(p.page in chosen and bool(p.text) for p in details)} pages; Undo restores prior text")
            else:self._set_pdf_status("Batch cancelled; original input unchanged")
        except Exception as exc:
            if self.root.winfo_exists():messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=self.root)
        finally:
            if session:session.close()
            self.modal_busy=False
    def open_review(self):
        if self.engine.active:return
        kind,rows,total,count=review_context(self.text_value())
        if not rows:
            self._set_pdf_status("No input rows to review")
            return
        self.modal_busy=True
        w=tk.Toplevel(self.root);w.title(tr(self,"Review input rows — read only"));w.geometry("840x550")
        w.transient(self.root);w.grab_set()
        try:
            summary_var=tk.StringVar();hint_var=tk.StringVar()
            ttk.Label(w,textvariable=summary_var,padding=10,style="Section.TLabel").pack(fill="x")
            typebar=ttk.Frame(w,padding=(10,0,10,5));typebar.pack(fill="x")
            ttk.Label(typebar,text="Review type").pack(side="left")
            kinds=("Auto","Dates","Amounts","Text")
            choice=ttk.Combobox(typebar,state="readonly",values=choice_labels(self.language,kinds),width=14)
            choice.current(0);choice.pack(side="left",padx=6)
            ttk.Label(w,textvariable=hint_var,padding=(10,0,10,8),wraplength=810).pack(fill="x")
            frame=ttk.Frame(w,padding=(10,0,10,8));frame.pack(fill="both",expand=True)
            frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
            columns=(("line","Row",60),("page","PDF page",75),("text","Raw text",330),("amount","Recognized amount",145),("note","Review note",185))
            tree=ttk.Treeview(frame,columns=tuple(c[0] for c in columns),show="headings")
            for col,title,width in columns:
                tree.heading(col,text=tr(self,title));tree.column(col,width=width,anchor="w",stretch=col in ("text","note"))
            tree.grid(row=0,column=0,sticky="nsew")
            sy=ttk.Scrollbar(frame,orient="vertical",command=tree.yview);sy.grid(row=0,column=1,sticky="ns")
            sx=ttk.Scrollbar(frame,orient="horizontal",command=tree.xview);sx.grid(row=1,column=0,sticky="ew")
            tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
            value=self.text_value();links=self.source_map.links(value)
            def refresh(_=None):
                kind,rows,total,count=review_context(value,kind=kinds[max(0,choice.current())])
                if kind=="Amounts":
                    summary=f"{len(rows)} rows • {count} recognized amount rows • amount subtotal: {total:,f}"
                    hint="Repeated values and non-amount text are informational. No original text is changed. Subtotal includes recognized amount rows only."
                elif kind=="Dates":
                    summary=f"Date review: {len(rows)} rows • {sum(date_only_rows(row.raw) for row in rows)} valid dates"
                    hint="Invalid dates, blanks and repeats are hints. Original text is unchanged."
                else:
                    summary=f"Text review: {len(rows)} rows"
                    hint="Blanks and repeats are hints, not errors. Original text is unchanged."
                summary_var.set(tr(self,summary));hint_var.set(tr(self,hint))
                tree.configure(displaycolumns=("line","page","text","amount","note") if kind=="Amounts" else ("line","page","text","note"))
                tree.delete(*tree.get_children())
                for row in rows:
                    location=links[row.line-1]
                    values=(row.line,location.page+1 if location else "",row.raw,"" if row.amount is None else str(row.amount),tr(self,row.note))
                    tree.insert("","end",values=values)
            choice.bind("<<ComboboxSelected>>",refresh);refresh()
            def confirm():
                self.input_needs_review=False
                self._set_pdf_status("Existing input confirmed for use")
                w.destroy()
            if self.input_needs_review:
                ttk.Button(w,text="Use reviewed input from previous document",command=confirm).pack(pady=(0,5))
            ttk.Button(w,text="Close",command=w.destroy).pack(pady=(0,8))
            translate_tree(self,w)
            self.root.wait_window(w)
        finally:self.modal_busy=False
    def _row_action_selected(self,_=None):
        self._manual_row_action()
        if self.key_var.get()=="Custom":
            self.sequence_var.set(", ".join(self.preferences.custom_sequence))
            self.action_var.set(str(self.preferences.custom_gap_ms))
    def edit_sequence(self):
        if self.engine.active or self.modal_busy:return
        self.modal_busy=True
        w=tk.Toplevel(self.root);w.title(tr(self,"Edit custom sequence"))
        w.transient(self.root);w.resizable(False,False)
        frame=ttk.Frame(w,padding=12);frame.pack(fill="both",expand=True)
        seq=[k.strip() for k in self.sequence_var.get().split(",")]
        try:seq=list(validate_sequence(seq))
        except ValueError:seq=list(self.preferences.custom_sequence)
        capture=SingleKeyCapture(seq,self.preferences.hotkeys)
        seq=capture.sequence
        ttk.Label(frame,text="Click Add, then press one key. Each click adds one key at the end.",wraplength=360).pack(anchor="w",pady=(0,6))
        bar=ttk.Frame(frame);bar.pack(fill="x")
        prompt=tk.StringVar(value=tr(self,"Ready to add"))
        capture_label=ttk.Label(bar,name="key_capture",textvariable=prompt,relief="sunken",padding=(8,6),takefocus=True)
        capture_label.pack(side="left",fill="x",expand=True)
        list_frame=ttk.Frame(frame);listbox=tk.Listbox(list_frame,height=7,exportselection=False,activestyle="dotbox")
        scroll=ttk.Scrollbar(list_frame,orient="vertical",command=listbox.yview)
        listbox.configure(yscrollcommand=scroll.set)
        listbox.pack(side="left",fill="both",expand=True);scroll.pack(side="right",fill="y")
        def redraw(index=None):
            listbox.delete(0,"end")
            for i,k in enumerate(seq,1):listbox.insert("end",f"{i}. {tr(self,k)}")
            if index is not None and seq:
                index=max(0,min(index,len(seq)-1));listbox.selection_set(index);listbox.see(index)
        def cancel_capture():
            capture.cancel()
            if not add_btn.winfo_exists():return
            add_btn.configure(text=tr(self,"Add"))
            prompt.set(tr(self,"Ready to add"))
        def add():
            if capture.armed:
                cancel_capture();return
            try:capture.begin()
            except ValueError as exc:prompt.set(tr(self,str(exc)));return
            add_btn.configure(text=tr(self,"Cancel add"))
            prompt.set(tr(self,"Press one key…"))
            capture_label.focus_set()
        def pressed(event):
            if not capture.armed:return
            try:key=capture.accept(event.keysym,event.state)
            except ValueError as exc:prompt.set(tr(self,str(exc)));return "break"
            add_btn.configure(text=tr(self,"Add"))
            prompt.set(tr(self,f"Added: {key}"))
            redraw(len(seq)-1);listbox.focus_set()
            return "break"
        add_btn=ttk.Button(bar,text="Add",command=add);add_btn.pack(side="left",padx=(6,0))
        capture_label.bind("<KeyPress>",pressed)
        capture_label.bind("<FocusOut>",lambda e:cancel_capture() if capture.armed else None)
        list_frame.pack(fill="both",expand=True,pady=6)
        controls=ttk.Frame(frame);controls.pack(fill="x")
        def move(offset):
            if capture.armed:cancel_capture()
            selection=listbox.curselection()
            if not selection:return
            i=selection[0];j=i+offset
            if 0<=j<len(seq):
                seq[i],seq[j]=seq[j],seq[i];redraw(j)
        def remove():
            if capture.armed:cancel_capture()
            selected=listbox.curselection()
            if selected:
                i=selected[0];seq.pop(i);redraw(i)
        ttk.Button(controls,text="Move up",command=lambda:move(-1)).pack(side="left")
        ttk.Button(controls,text="Move down",command=lambda:move(1)).pack(side="left",padx=4)
        ttk.Button(controls,text="Remove",command=remove).pack(side="left")
        gap=tk.StringVar(value=self.action_var.get())
        gapbar=ttk.Frame(frame);gapbar.pack(fill="x",pady=(10,0))
        ttk.Label(gapbar,text="Key gap (ms)").pack(side="left")
        ttk.Spinbox(gapbar,textvariable=gap,from_=0,to=5000,width=8).pack(side="right")
        ttk.Label(frame,text=f"1–{MAX_SEQUENCE} keys. Stop ({self.preferences.hotkeys[1]}) remains available between keys.",wraplength=360).pack(anchor="w",pady=8)
        footer=ttk.Frame(frame);footer.pack(fill="x")
        def save():
            try:
                old=self.preferences.custom_sequence,self.preferences.custom_gap_ms
                self.preferences.set_custom_sequence(seq,int(gap.get()))
                try:self.preferences.save()
                except OSError:
                    self.preferences.set_custom_sequence(*old);raise
                self._manual_row_action()
                self.sequence_var.set(", ".join(self.preferences.custom_sequence))
                self.action_var.set(str(self.preferences.custom_gap_ms));self.key_var.set("Custom")
                w.destroy()
            except (ValueError,OSError) as exc:messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=w)
        ttk.Button(footer,text="Cancel",command=w.destroy).pack(side="right")
        ttk.Button(footer,text="Save sequence",command=save).pack(side="right",padx=5)
        redraw(0);listbox.focus_set()
        w.grab_set()
        try:
            translate_tree(self,w)
            self.root.wait_window(w)
        finally:self.modal_busy=False
    def _apply_settings(self,settings):
        self._manual_row_action()
        key=settings["key"]
        sequence=tuple(settings.get("row_sequence") or self.preferences.custom_sequence)
        if key not in DISPLAY_KEYS:
            sequence=Config(key=key).actions();key="Custom"
        self.key_var.set(key)
        self.char_var.set(str(settings["char_ms"]));self.delay_var.set(str(settings["line_ms"]))
        self.action_var.set(str(settings.get("action_ms",200)));self.pre_var.set(str(settings.get("pre_ms",0)))
        self.sequence_var.set(", ".join(sequence))
    def apply_template(self,name):
        if self.engine.active or not self.view:raise ValueError("Open a PDF before applying a template")
        if self.smart_first is not None or self.smart_edit is not None:raise ValueError("Finish or cancel the current selection before applying a template")
        rect=self.preferences.template_rect(name,(self.view.width,self.view.height))
        if self._smart_mode() and self.index in self.smart_regions:
            raise ValueError("Close the existing smart selection before applying a template.")
        text,locations=self.view.extract_with_locations(rect,self._smart_mode())
        if not text:raise ValueError("No text in this template selection; existing input retained")
        settings=self.preferences.templates[name]["settings"]
        # Preview extracted text before input; never inject or start automatically.
        self.selection=rect;self.selected_text=text
        previous=self.text_value()
        prepared=self._source_capture(text,self._page_locations(locations),self.append_var.get())
        if self._smart_mode():
            self.smart_regions[self.index]=(rect,Capture.create(previous,prepared,self.append_var.get()),text)
        self._draw_selection()
        self._apply_settings(settings)
        self.count_var.set(str(settings["countdown"]));self.mode_var.set(settings["mode"])
        self.last_var.set(settings["last_key"]);self.blank_var.set(settings["ignore_blank"]);self.trim_var.set(settings["trim"])
        self.start_var.set("1");self.end_var.set("0")
        self._set_pdf_status("Template applied; review selection edge" if self.view.edge_warning_count(rect,self._smart_mode()) else "Template applied. Review extracted text before starting.")
        return True
    def edit_templates(self):
        if self.engine.active or self.modal_busy:return
        self.modal_busy=True
        w=tk.Toplevel(self.root);w.title(tr(self,"PDF selection templates"));w.transient(self.root)
        frame=ttk.Frame(w,padding=12);frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="Save only selection geometry and input settings. No PDF text or file paths are stored.",wraplength=390).pack(anchor="w")
        tree=ttk.Treeview(frame,columns=("name","size"),show="headings",height=7,selectmode="browse")
        tree.heading("name",text=tr(self,"Template"));tree.heading("size",text=tr(self,"Page size (pt)"))
        tree.column("name",width=225);tree.column("size",width=120)
        tree.pack(fill="both",expand=True,pady=8)
        template_names={}
        def refresh():
            tree.delete(*tree.get_children());template_names.clear()
            for index,(name,t) in enumerate(self.preferences.templates.items()):
                iid=f"template{index}";template_names[iid]=name
                width,height=t["page_size"];tree.insert("","end",iid=iid,values=(name,f"{width:g} × {height:g}"))
        def selected():
            selection=tree.selection()
            return template_names.get(selection[0]) if selection else None
        def save_current():
            if not self.selection or not self.view:
                messagebox.showwarning(APP_TITLE,tr(self,"Draw a PDF selection first."),parent=w);return
            name=simpledialog.askstring(APP_TITLE,tr(self,"Template name (avoid customer information):"),parent=w)
            if not name:return
            name=name.strip()
            if name in self.preferences.templates and not messagebox.askyesno(APP_TITLE,tr(self,"Replace this template?"),parent=w):return
            try:
                cfg=self._config();cfg.validate()
                old=dict(self.preferences.templates)
                from dataclasses import asdict
                self.preferences.save_template(name,self.selection,(self.view.width,self.view.height),asdict(cfg))
                try:self.preferences.save()
                except OSError:self.preferences.templates=old;raise
                refresh()
            except (ValueError,OSError) as exc:messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=w)
        def apply():
            name=selected()
            if not name:return
            try:self.apply_template(name);w.destroy()
            except (ValueError,RuntimeError) as exc:messagebox.showwarning(APP_TITLE,tr(self,str(exc)),parent=w)
        def delete():
            name=selected()
            if not name or not messagebox.askyesno(APP_TITLE,tr(self,"Delete this template?"),parent=w):return
            old=self.preferences.templates.pop(name)
            try:self.preferences.save();refresh()
            except OSError as exc:self.preferences.templates[name]=old;messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=w)
        bar=ttk.Frame(frame);bar.pack(fill="x")
        ttk.Button(bar,text="Save selection…",command=save_current).pack(side="left")
        ttk.Button(bar,text="Apply template",command=apply).pack(side="left",padx=4)
        ttk.Button(bar,text="Delete",command=delete).pack(side="left")
        ttk.Button(bar,text="Close",command=w.destroy).pack(side="right")
        refresh();w.grab_set()
        try:
            translate_tree(self,w)
            self.root.wait_window(w)
        finally:self.modal_busy=False
    def edit_hotkeys(self):
        if self.engine.active:return
        self.modal_busy=True
        w=tk.Toplevel(self.root);w.title(tr(self,"Global hotkeys"));w.transient(self.root);w.grab_set()
        choices=[]
        try:
            for index,(label,key) in enumerate(zip(("Start / Next","Emergency stop"),self.preferences.hotkeys)):
                ttk.Label(w,text=label,padding=8).grid(row=index,column=0,sticky="w")
                var=tk.StringVar(value=key);choices.append(var)
                ttk.Combobox(w,textvariable=var,values=HOTKEY_CHOICES,state="readonly",width=8).grid(row=index,column=1,padx=8,pady=4)
            def save():
                try:
                    keys=validate_hotkeys([v.get() for v in choices])
                    validate_control_sequence(self.preferences.custom_sequence,keys)
                    if self.key_var.get()=="Custom":validate_control_sequence(tuple(v.strip() for v in self.sequence_var.get().split(",")),keys)
                    if sys.platform=="win32" and keys!=self.preferences.hotkeys:
                        original=self.preferences.hotkeys
                        self.hotkeys.close()
                        while not self.queue.empty():
                            try:self.queue.get_nowait()
                            except Empty:break
                        candidate=Hotkeys(self.queue,keys)
                        if candidate.errors:
                            candidate.close();self.hotkeys=Hotkeys(self.queue,original)
                            self._update_hotkey_labels();self.last_state=None
                            raise ValueError("Could not register keys: "+"; ".join(candidate.errors)+"; original keys restored")
                        self.hotkeys=candidate
                    self.preferences.hotkeys=keys
                    self.preferences.save()
                    self._update_hotkey_labels();self.last_state=None
                    w.destroy()
                except (ValueError,OSError) as exc:messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=w)
            ttk.Button(w,text="Apply",command=save).grid(row=3,column=0,padx=8,pady=8)
            ttk.Button(w,text="Cancel",command=w.destroy).grid(row=3,column=1,padx=8,pady=8)
            translate_tree(self,w)
            self.root.wait_window(w)
        finally:self.modal_busy=False
    def _register_drop(self):
        if not self.dnd: return
        from tkinterdnd2 import DND_FILES
        def dropped(event):
            if self.engine.active: return "refuse_drop"
            try:
                names=self.root.tk.splitlist(event.data)
                pdfs=[name for name in names if Path(name).suffix.lower()==".pdf"]
                if not pdfs: raise ValueError("Drop a PDF file")
                return "copy" if self.open_pdf(pdfs[0]) else "refuse_drop"
            except Exception as exc:
                messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=self.root)
                return "refuse_drop"
        for widget in (self.root,self.canvas):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>",dropped)
    def _find_shortcut(self,event=None):
        if event is not None and event.widget.winfo_toplevel()!=self.root:return
        if not self.engine.active and not self.modal_busy:
            if not self.search.frame.winfo_ismapped():self.search.toggle()
            else:self.search.entry.focus_set();self.search.entry.selection_range(0,"end")
        return "break"
    def open_dialog(self):
        if self.engine.active: return
        path=filedialog.askopenfilename(filetypes=[(tr(self,"PDF files"),"*.pdf"),(tr(self,"All files"),"*.*")],parent=self.root)
        if path: self.open_pdf(path)
    def open_pdf(self,path):
        if self.engine.active: return
        new_doc=None
        try:
            new_doc=PDFDocument(path)
            new_view=new_doc.page(0)
            # Fail without losing the current open PDF.
            image=new_view.render(self.zoom/100)
        except Exception as exc:
            if new_doc: new_doc.close()
            messagebox.showerror(APP_TITLE,tr(self,f"Could not open PDF: {exc}"),parent=self.root)
            return
        self.search.reset();self.search.query.set("");self.loupe.reset()
        if self.doc: self.doc.close()
        self.doc,self.view=new_doc,new_view
        self.path=Path(path)
        self.index=0; self.selection=None; self.selected_text=""
        self.smart_regions.clear();self._clear_smart_gesture();self.drag_start=None
        self.source_map.invalidate();self._clear_source_location();self.last_selection_cache=None
        self.editor.edit_modified(False)
        self.input_needs_review=bool(self.text_value()) and not self.append_var.get()
        self._display_image(image,reset=True)
        if self.input_needs_review:
            self._set_pdf_status("Previous input retained. Select new text or use Review to confirm it before typing.")
        return True
    def goto(self,index):
        if not self.doc or self.engine.active: return
        if not 0<=index<len(self.doc):
            self.page_var.set(str(self.index+1)); return
        self.loupe.reset()
        try:
            self.view=self.doc.page(index)
            image=self.view.render(self.zoom/100)
        except Exception as exc:
            messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=self.root)
            try: self.view=self.doc.page(self.index)
            except Exception: self.view=None
            self.page_var.set(str(self.index+1)); return
        self.index=index
        self._clear_source_location();self.last_selection_cache=None
        self._clear_smart_gesture();self.drag_start=None
        self._restore_smart_region()
        self._display_image(image,reset=True)
    def go_page(self,_=None):
        try: self.goto(int(self.page_var.get())-1)
        except ValueError: self.page_var.set(str(self.index+1))
    def set_zoom(self,zoom):
        if self.engine.active:
            self.zoom_var.set(f"{self.zoom}%"); return
        if not self.view or zoom==self.zoom:
            self.zoom=zoom; self.zoom_var.set(f"{zoom}%"); return
        try: image=self.view.render(zoom/100)
        except Exception as exc:
            self.zoom_var.set(f"{self.zoom}%")
            messagebox.showwarning(APP_TITLE,tr(self,str(exc)),parent=self.root); return
        self.zoom=zoom; self.zoom_var.set(f"{zoom}%")
        self._display_image(image,reset=False)
    def change_zoom(self,d):
        pos=ZOOMS.index(self.zoom)
        self.set_zoom(ZOOMS[max(0,min(len(ZOOMS)-1,pos+d))])
    def _display_image(self,image,reset):
        old_x,old_y=self.canvas.xview()[0],self.canvas.yview()[0]
        self.loupe.reset();self.preview_image=image
        self.image=ImageTk.PhotoImage(image,master=self.root)
        self.canvas.delete("all")
        self.image_size=image.size
        w,h=image.size
        self.canvas.create_image(MARGIN,MARGIN,image=self.image,anchor="nw")
        self.canvas.configure(scrollregion=(0,0,w+2*MARGIN,h+2*MARGIN))
        self.canvas.xview_moveto(0 if reset else old_x); self.canvas.yview_moveto(0 if reset else old_y)
        self.page_var.set(str(self.index+1)); self.page_total.configure(text=f"/ {len(self.doc)}")
        hint="Click two corners to select" if self._smart_mode() else "Drag over the text column"
        if self._smart_mode() and self.index in self.smart_regions:hint="Drag handles to adjust; × closes selection"
        elif self.smart_first is not None:hint="Click the second corner (Esc to cancel)"
        self._set_pdf_status(f"{self.path.name} • "+(hint if self.view.has_text else "No selectable text layer on this page. OCR is not used."))
        if self.selection and self.selected_text and not self.drag_start and self.smart_first is None and self.smart_edit is None:
            if self.view.edge_warning_count(self.selection,self._smart_mode()):
                self._selection_feedback(len(self.selected_text.splitlines()),self.selection,self._smart_mode())

        self.rect_id=None
        self._draw_selection()
        self._draw_source_location()
        self.search.draw()
        self._schedule_pdf_gutter()
    def _schedule_pdf_gutter(self):
        if self.closing or self.pdf_gutter_pending is not None:return
        def redraw():
            self.pdf_gutter_pending=None
            if not self.closing:self._redraw_pdf_gutter()
        self.pdf_gutter_pending=self.root.after_idle(redraw)
    def _redraw_pdf_gutter(self):
        self.pdf_gutter.delete("all")
        if not self.view:return
        p=self.palette
        positions=self.view.row_positions
        width=max(34,12+len(str(max(1,len(positions))))*8)
        if int(float(self.pdf_gutter.cget("width")))!=width:self.pdf_gutter.configure(width=width)
        rect=self.smart_preview if self._smart_mode() and self.smart_preview is not None else self.selection
        key=(self.view,rect,self._smart_mode())
        if self.last_selection_cache!=key:
            self.last_selection_cache=key
            self.last_selection_rows=set(self.view.selected_rows(rect,smart=self._smart_mode())) if rect else set()
        selected=self.last_selection_rows
        label_key=(self.view,self.image_size[1])
        if self.row_label_key!=label_key:
            self.row_label_key=label_key
            self.row_label_index=RowLabelIndex(positions,self.image_size[1],MARGIN)
        for number,y in self.row_label_index.visible(self.canvas.canvasy(0),self.canvas.winfo_height()):
            active=number in selected
            if active:self.pdf_gutter.create_rectangle(0,y-5,width,y+5,fill=p["pdf_row_bg"],outline="",tags=("pdf-row-highlight",))
            self.pdf_gutter.create_text(width-6,y,text=str(number),anchor="e",fill=p["pdf_row_fg"] if active else p["muted"],font=("Consolas",8,"bold" if active else "normal"),tags=("pdf-row",))
    def _smart_mode(self):return self.selection_mode_var.get()==MODES[1]
    def _restore_smart_region(self):
        region=self.smart_regions.get(self.index) if self._smart_mode() else None
        self.selection=region[0] if region else None
        self.selected_text=region[2] if region else ""
    def _clear_smart_gesture(self):
        self.smart_first=None;self.smart_edit=None;self.smart_preview=None
        if hasattr(self,"loupe"):self.loupe.hide()
        if self.smart_redraw is not None:
            try:self.root.after_cancel(self.smart_redraw)
            except tk.TclError:pass
            self.smart_redraw=None
    def _selection_mode_changed(self):
        if self.engine.active:return
        self._clear_smart_gesture();self.drag_start=None;self._restore_smart_region()
        self._draw_selection()
        self._set_pdf_status(("Drag handles to adjust; × closes selection" if self.index in self.smart_regions else "Click two corners to select") if self._smart_mode() else "Drag over the text column")
    def cancel_smart_gesture(self,_=None):
        self.loupe.hide()
        if self.drag_start is not None:
            self.drag_start=None;self.selection=None;self._draw_selection();return "break"
        if self.smart_first is None and self.smart_edit is None:return
        self._clear_smart_gesture();self._restore_smart_region();self._draw_selection()
        self._set_pdf_status("Selection adjustment cancelled")
        return "break"
    def close_smart_selection(self):
        if self.engine.active:return
        self._clear_smart_gesture();self.smart_regions.pop(self.index,None)
        self._restore_smart_region();self._draw_selection()
        self._set_pdf_status("Selection closed; extracted text retained")
    def _canvas_xy(self,point):
        return MARGIN+point[0]*self.image_size[0],MARGIN+point[1]*self.image_size[1]
    def _norm_point(self,event):
        x,y=self._point(event)
        return normalize_selection((x,y,x,y),(MARGIN,MARGIN),self.image_size)[:2]
    def _close_xy(self,rect):
        x,y=self._canvas_xy((rect[2],rect[1]))
        return x+9,y-9
    def _smart_hit(self,event,rect):
        x,y=self._point(event)
        cx,cy=self._close_xy(rect)
        if abs(x-cx)<=8 and abs(y-cy)<=8:return "close"
        candidates=[]
        for name,point in handle_points(rect).items():
            px,py=self._canvas_xy(point)
            if abs(x-px)<=7 and abs(y-py)<=7:candidates.append(((x-px)**2+(y-py)**2,name))
        if candidates:return min(candidates)[1]
        l,t=self._canvas_xy(rect[:2]);r,b=self._canvas_xy(rect[2:])
        return "move" if l<=x<=r and t<=y<=b else None
    def _draw_selection(self):
        self._schedule_pdf_gutter()
        self.canvas.delete("selection-overlay")
        self.rect_id=None
        rect=self.smart_preview if self._smart_mode() and self.smart_preview is not None else self.selection
        if not rect:return
        l,t=self._canvas_xy(rect[:2]);r,b=self._canvas_xy(rect[2:])
        if self._smart_mode() and self.view:
            boxes=self.view.smart_boxes(rect)
            for box in boxes:
                x1,y1=self._canvas_xy(box[:2]);x2,y2=self._canvas_xy(box[2:])
                self.canvas.create_rectangle(x1,y1,x2,y2,fill="#6ee7b7",stipple="gray50",outline="",tags=("selection-overlay","smart-highlight"))
        self.rect_id=self.canvas.create_rectangle(l,t,r,b,outline="#0d9488",width=2,dash=(5,2),tags=("selection-overlay",))
        if self._smart_mode() and self.index in self.smart_regions and self.smart_first is None:
            for point in handle_points(rect).values():
                x,y=self._canvas_xy(point)
                self.canvas.create_rectangle(x-4,y-4,x+4,y+4,fill="#ffffff",outline="#0d9488",width=2,tags=("selection-overlay","smart-handle"))
            x,y=self._close_xy(rect)
            self.canvas.create_rectangle(x-8,y-8,x+8,y+8,fill="#0d9488",outline="",tags=("selection-overlay","smart-close"))
            self.canvas.create_text(x,y,text="×",fill="white",font=("Segoe UI",11,"bold"),tags=("selection-overlay","smart-close"))
        self.canvas.tag_raise("search-match");self.canvas.tag_raise("loupe")
    def _schedule_smart_redraw(self):
        if self.smart_redraw is None:
            def redraw():
                self.smart_redraw=None
                if not self.closing:self._draw_selection()
            self.smart_redraw=self.root.after(25,redraw)
    def smart_motion(self,event):
        self.loupe.motion(event)
        if not self.view or self.engine.active or not self._smart_mode():return
        if self.smart_first is not None:
            p=self._norm_point(event);a=self.smart_first
            self.smart_preview=(min(a[0],p[0]),min(a[1],p[1]),max(a[0],p[0]),max(a[1],p[1]))
            self._schedule_smart_redraw()
        elif self.smart_edit is not None:
            rect,handle,start=self.smart_edit
            self.smart_preview=edit_rect(rect,handle,start,self._norm_point(event))
            self._schedule_smart_redraw()
    def _commit_smart(self,rect):
        old=self.smart_regions.get(self.index)
        self._clear_smart_gesture()
        if not rect or (rect[2]-rect[0])*self.image_size[0]<3 or (rect[3]-rect[1])*self.image_size[1]<3:
            self._restore_smart_region();self._draw_selection();return
        text,locations=self.view.extract_with_locations(rect,True)
        if not text:
            self._restore_smart_region();self._draw_selection()
            self._selection_feedback(0,rect,True);return
        current=self.text_value()
        prepared,count=self._auto_date_batch(text)
        capture=old[1].adjust(current,prepared) if old else Capture.create(current,prepared,self.append_var.get())
        if capture is None:
            self.modal_busy=True
            try:replace=messagebox.askyesno(APP_TITLE,tr(self,"Input changed since this selection. Replace all input with the adjusted selection?"),default="no",parent=self.root)
            finally:self.modal_busy=False
            if not replace:
                self._restore_smart_region();self._draw_selection();self._set_pdf_status("Selection adjustment cancelled");return
            capture=Capture.create(current,prepared,False)
        self.smart_regions[self.index]=(rect,capture,text)
        self.selection=rect;self.selected_text=text
        refs=self._page_locations(locations)
        if old and capture.prefix==old[1].prefix and current==capture.prefix+old[1].selected+capture.suffix:
            self.source_map.adjust(current,capture.prefix,old[1].selected,prepared,capture.suffix,refs)
        elif capture.prefix:
            self.source_map.capture(current,prepared,refs,True)
        else:
            self.source_map.replace(capture.result,refs)
        self._replace_auto_batch(capture.prefix+text+capture.suffix,capture.result,count,bool(old) or not self.append_var.get(),self.source_map.locations)
        self._draw_selection()
        self._selection_feedback(len(text.splitlines()),rect,True)
    def _smart_begin(self,event):
        self._cancel_date_prompt()
        region=self.smart_regions.get(self.index)
        if region:
            hit=self._smart_hit(event,region[0])
            if hit=="close":self.close_smart_selection();return
            if hit:
                self.smart_edit=(region[0],hit,self._norm_point(event)); self.smart_preview=region[0]
            else:self._set_pdf_status("Close the existing smart selection before creating another.")
            return
        point=self._norm_point(event)
        if self.smart_first is None:
            self.smart_first=point;self.smart_preview=(*point,*point);self._draw_selection()
            self._set_pdf_status("Click the second corner (Esc to cancel)")
        else:
            a=self.smart_first
            self._commit_smart((min(a[0],point[0]),min(a[1],point[1]),max(a[0],point[0]),max(a[1],point[1])))
    def _wheel(self,event,horizontal):
        self.loupe.hide()
        count=max(1,abs(event.delta)//120)
        direction=-count*3 if event.delta>0 else count*3
        if horizontal:self.canvas.xview_scroll(direction,"units")
        else:self.canvas.yview_scroll(direction,"units")
        return "break"
    def _point(self,e):
        return self.canvas.canvasx(e.x),self.canvas.canvasy(e.y)
    def select_begin(self,e):
        if not self.view or self.engine.active or self.modal_busy: return
        self._clear_source_location()
        if self._smart_mode():
            self.canvas.focus_set();self._smart_begin(e)
            if self.smart_first is not None or self.smart_edit is not None:self.loupe.motion(e)
            else:self.loupe.hide()
            return
        self.canvas.focus_set();self.drag_start=self._point(e)
        self.selection=None
        self._draw_selection();self.loupe.motion(e)
    def select_move(self,e):
        if self._smart_mode():self.smart_motion(e);return
        if self.drag_start is None or self.engine.active: return
        self.selection=normalize_selection((*self.drag_start,*self._point(e)),(MARGIN,MARGIN),self.image_size)
        self._draw_selection();self.loupe.motion(e)
    def select_end(self,e):
        if self._smart_mode():
            if self.smart_edit is not None and not self.engine.active:
                rect,handle,start=self.smart_edit
                updated=edit_rect(rect,handle,start,self._norm_point(e))
                if updated==rect:self.cancel_smart_gesture()
                else:self._commit_smart(updated)
            return
        if self.drag_start is None or self.engine.active: return
        self.select_move(e); self.drag_start=None;self.loupe.hide()
        if self.selection:
            l,t,r,b=self.selection
            if (r-l)*self.image_size[0]<3 or (b-t)*self.image_size[1]<3:
                self.selection=None; self.selected_text=""; self._draw_selection(); return
            try: self.selected_text,locations=self.view.extract_with_locations(self.selection)
            except Exception as exc:
                messagebox.showerror(APP_TITLE,tr(self,str(exc)),parent=self.root); return
            if self.selected_text:self._source_capture(self.selected_text,self._page_locations(locations),self.append_var.get())
            count=len(self.selected_text.split("\n")) if self.selected_text else 0
            self._selection_feedback(count,self.selection,False)
    def text_value(self): return self.editor.get("1.0","end-1c")
    def replace_text(self,value,new_batch=True,source_links=None):
        if self.engine.active:return
        self.input_needs_review=False
        self.auto_year_notice=""
        old=self.text_value()
        self.source_map.replace(value,source_links or ())
        self._clear_source_location()
        self._reset_run_marks()
        if value==old:
            self._schedule_gutter()
            return
        if (new_batch and old) or not value:
            self._reset_row_action()
            self.start_var.set("1");self.end_var.set("0")
        self.editor.edit_separator()
        self.editor.configure(autoseparators=False)
        try:
            self.editor.delete("1.0","end")
            self.editor.insert("1.0",value)
        finally:
            self.editor.configure(autoseparators=True)
            self.editor.edit_separator()
        self.editor.edit_modified(False)
        self._update_lines()
    def generate_numbers(self):
        """Collect sequence parameters in a small in-window modal; never type automatically."""
        if self.engine.active or self.modal_busy or self.closing:return
        self.modal_busy=True
        previous=self.root.focus_displayof()
        panel=ttk.Frame(self.root,name="number_generator",padding=16,borderwidth=2,relief="ridge")
        result=None
        fields=[]
        def cancel(_=None):
            if panel.winfo_exists():panel.destroy()
            return "break"
        def generate(_=None):
            nonlocal result
            try:
                result=generate_number_rows(*(field.get() for field in fields))
            except ValueError as exc:
                error.configure(text=tr(self,str(exc)))
                return "break"
            return cancel()
        ttk.Label(panel,text="Generate numbers",style="Section.TLabel").grid(row=0,column=0,columnspan=2,sticky="w",pady=(0,8))
        for row,(label,name,default) in enumerate((
                ("Starting value","initial_value","1"),("Increment","step_value","1"),("Number of rows","row_count","10")),1):
            ttk.Label(panel,text=label).grid(row=row,column=0,sticky="w",padx=(0,12),pady=4)
            entry=ttk.Entry(panel,name=name,width=18)
            entry.insert(0,default);entry.grid(row=row,column=1,sticky="ew",pady=4)
            fields.append(entry)
        ttk.Label(panel,text="Replaces input text. Undo restores the previous content.",wraplength=330,justify="left").grid(row=4,column=0,columnspan=2,sticky="w",pady=(8,4))
        error=ttk.Label(panel,name="error_message",text="",foreground=self.palette["error"],wraplength=330,justify="left")
        error.grid(row=5,column=0,columnspan=2,sticky="w")
        cancel_btn=ttk.Button(panel,name="cancel",text="Cancel",command=cancel)
        cancel_btn.grid(row=6,column=0,sticky="ew",padx=(0,5),pady=(8,0))
        generate_btn=ttk.Button(panel,name="generate",text="Generate and replace",command=generate)
        generate_btn.grid(row=6,column=1,sticky="ew",pady=(8,0))
        panel.columnconfigure(1,weight=1)
        controls=fields+[cancel_btn,generate_btn]
        for idx,widget in enumerate(controls):
            def focus(target):
                target.focus_set()
                return "break"
            widget.bind("<Tab>",lambda e,target=controls[(idx+1)%len(controls)]:focus(target))
            widget.bind("<Shift-Tab>",lambda e,target=controls[(idx-1)%len(controls)]:focus(target))
            widget.bind("<ISO_Left_Tab>",lambda e,target=controls[(idx-1)%len(controls)]:focus(target))
            widget.bind("<Escape>",cancel)
            widget.bind("<Return>",cancel if widget is cancel_btn else generate)
        try:
            translate_tree(self,panel)
            panel.place(relx=.5,rely=.5,anchor="center")
            panel.lift();panel.update_idletasks();panel.grab_set()
            fields[0].focus_set();fields[0].selection_range(0,"end")
            self.root.wait_window(panel)
        except tk.TclError:
            if not self.closing:raise
        finally:
            self.modal_busy=False
            if not self.closing:
                if panel.winfo_exists():panel.destroy()
                if previous is not None and previous.winfo_exists() and self.root.focus_displayof() is not None:
                    previous.focus_set()
        if result is not None and not self.closing:
            self._reset_row_action()
            self.start_var.set("1");self.end_var.set("0")
            self.replace_text(result)
            self.editor.focus_set()

    def complete_years(self):
        """Add a custom year to valid whole M/D editor rows, only on confirmation."""
        if self.engine.active or self.modal_busy or self.closing:return
        self.modal_busy=True
        previous=self.root.focus_displayof()
        original=self.text_value()
        result=None
        panel=ttk.Frame(self.root,name="date_year",padding=16,borderwidth=2,relief="ridge")
        year=tk.StringVar(value=self.preferences.settings["date_year"] or str(date.today().year))
        def cancel(_=None):
            if panel.winfo_exists():panel.destroy()
            return "break"
        def preview(*_):
            try:
                position="before" if position_box.current()==1 else "after"
                value,count=complete_date_years(original,year.get(),position)
                example=complete_date_years("12/31",year.get(),position)[0]
            except ValueError as exc:
                summary.configure(text=tr(self,str(exc)))
                apply_btn.configure(state="disabled");save_btn.configure(state="disabled")
                return None
            summary.configure(text=tr(self,f"{count} date rows will be completed")+f"\n12/31 → {example}")
            apply_btn.configure(state="normal" if count else "disabled");save_btn.configure(state="normal")
            return value if count else None
        def apply(_=None):
            nonlocal result
            updated=preview()
            if updated is None or not save_config():return "break"
            result=updated
            return cancel()
        def save_config():
            try:complete_date_years("",year.get())
            except ValueError as exc:
                summary.configure(text=tr(self,str(exc)));return False
            changed={"date_year":year.get().strip(),"date_year_position":"before" if position_box.current()==1 else "after"}
            previous_settings={key:self.preferences.settings[key] for key in changed}
            self.preferences.set_settings(changed)
            try:self.preferences.save()
            except OSError as exc:
                self.preferences.set_settings(previous_settings)
                summary.configure(text=tr(self,"Could not save local settings: ")+str(exc));return False
            return True
        def save_only(_=None):
            if save_config():return cancel()
            return "break"
        ttk.Label(panel,text="Add missing year",style="Section.TLabel").grid(row=0,column=0,columnspan=3,sticky="w",pady=(0,8))
        ttk.Label(panel,text="Year").grid(row=1,column=0,sticky="w",padx=(0,12),pady=4)
        field=ttk.Entry(panel,name="year",width=18,textvariable=year)
        field.grid(row=1,column=1,columnspan=2,sticky="ew",pady=4)
        ttk.Label(panel,text="Year position").grid(row=2,column=0,sticky="w",padx=(0,12),pady=4)
        position_box=ttk.Combobox(panel,name="position",state="readonly",width=24,
            values=(tr(self,"M/D/YYYY (year last)"),tr(self,"YYYY/M/D (year first)")))
        position_box.current(1 if self.preferences.settings["date_year_position"]=="before" else 0)
        position_box.grid(row=2,column=1,columnspan=2,sticky="ew",pady=4)
        ttk.Label(panel,text="Only valid US M/D rows gain the selected year. Other rows stay unchanged. Undo is available.",wraplength=330,justify="left").grid(row=3,column=0,columnspan=3,sticky="w",pady=(8,4))
        summary=ttk.Label(panel,name="summary",text="",wraplength=330,justify="left")
        summary.grid(row=4,column=0,columnspan=3,sticky="w",pady=(4,0))
        cancel_btn=ttk.Button(panel,name="cancel",text="Cancel",command=cancel)
        cancel_btn.grid(row=5,column=0,sticky="ew",padx=(0,5),pady=(8,0))
        save_btn=ttk.Button(panel,name="save",text="Save settings",command=save_only)
        save_btn.grid(row=5,column=1,sticky="ew",padx=(0,5),pady=(8,0))
        apply_btn=ttk.Button(panel,name="apply",text="Complete",command=apply)
        apply_btn.grid(row=5,column=2,sticky="ew",pady=(8,0))
        panel.columnconfigure(1,weight=1);panel.columnconfigure(2,weight=1)
        controls=[field,position_box,cancel_btn,save_btn,apply_btn]
        for idx,widget in enumerate(controls):
            def focus(target):
                target.focus_set()
                return "break"
            widget.bind("<Tab>",lambda e,target=controls[(idx+1)%len(controls)]:focus(target))
            widget.bind("<Shift-Tab>",lambda e,target=controls[(idx-1)%len(controls)]:focus(target))
            widget.bind("<ISO_Left_Tab>",lambda e,target=controls[(idx-1)%len(controls)]:focus(target))
            widget.bind("<Escape>",cancel)
            if widget is not position_box:widget.bind("<Return>",cancel if widget is cancel_btn else save_only if widget is save_btn else apply)
        position_box.bind("<<ComboboxSelected>>",preview)
        trace=year.trace_add("write",preview)
        try:
            translate_tree(self,panel);preview()
            panel.place(relx=.5,rely=.5,anchor="center")
            panel.lift();panel.update_idletasks();panel.grab_set()
            field.focus_set();field.selection_range(0,"end")
            self.root.wait_window(panel)
        except tk.TclError:
            if not self.closing:raise
        finally:
            try:year.trace_remove("write",trace)
            except tk.TclError:pass
            self.modal_busy=False
            if not self.closing:
                if panel.winfo_exists():panel.destroy()
                if previous is not None and previous.winfo_exists() and self.root.focus_displayof() is not None:
                    previous.focus_set()
        if result is not None and not self.closing:
            # This is an explicit edit: preserve selected input range/manual action.
            # Source links are invalidated as for ordinary editor changes.
            self.replace_text(result,new_batch=False)
            self.editor.focus_set()

    def undo_input(self):
        if self.engine.active:return
        try:self.editor.edit_undo()
        except tk.TclError:return
        self.auto_year_notice=""
        self.source_map.invalidate();self._clear_source_location();self._reset_run_marks()
        self._update_lines()
    def _text_changed(self,_=None):
        if self.editor.edit_modified():
            self.auto_year_notice=""
            self.source_map.invalidate();self._clear_source_location();self._reset_run_marks()
            self.input_needs_review=False
            self.editor.edit_modified(False)
            self._update_lines()
    def _reset_row_action(self):
        self.row_action_manual=False
        default="Enter" if self.auto_date_var.get() else self.preferences.settings["row_action"]
        if self.key_var.get()!=default:self.key_var.set(default)
    def _sync_date_checkbox(self):
        self.date_confirm_check.configure(state="disabled" if self.engine.active else "normal")
    def _toggle_date_suggestion(self):
        if self.engine.active:return
        self._reset_row_action()
        self._update_lines()
    def _manual_row_action(self,_=None):
        self.row_action_manual=True
        self.preferences.set_settings({"row_action":self.key_var.get()})
    def _toggle_auto_year(self):
        previous=self.preferences.settings["auto_year"]
        self.preferences.set_settings({"auto_year":self.auto_year_var.get()})
        try:self.preferences.save()
        except OSError as exc:
            self.preferences.set_settings({"auto_year":previous});self.auto_year_var.set(previous)
            messagebox.showerror(APP_TITLE,tr(self,"Could not save local settings: ")+str(exc),parent=self.root)
    def _paste_new_batch(self,_=None):
        if self.engine.active or self.modal_busy or self.closing:return
        selected=self.editor.tag_ranges("sel")
        full=bool(selected and self.editor.compare(selected[0],"==","1.0") and self.editor.compare(selected[-1],">=","end-1c"))
        if full:
            self._reset_row_action()
            self.start_var.set("1");self.end_var.set("0")
        if not self.auto_year_var.get():return
        try:raw=self.editor.clipboard_get().replace("\r\n","\n").replace("\r","\n")
        except tk.TclError:return
        prepared,count=self._auto_date_batch(raw)
        if not count:return
        current=self.text_value()
        first,last=(selected[0],selected[-1]) if selected else (self.editor.index("insert"),)*2
        prefix=self.editor.get("1.0",first);suffix=self.editor.get(last,"end-1c")
        # Do not interpret a partial-line paste as a new date batch.
        if prefix and not prefix.endswith("\n"):return
        if suffix and not (suffix.startswith("\n") or raw.endswith("\n") and self.editor.index(last).endswith(".0")):return
        self._replace_auto_batch(prefix+raw+suffix,prefix+prepared+suffix,count,full or not current)
        inserted=prefix+prepared
        line=inserted.count("\n")+1;column=len(inserted.rsplit("\n",1)[-1])
        self.editor.mark_set("insert",f"{line}.{column}")
        self.editor.see("insert")
        return "break"
    def _should_confirm_start(self,target):
        return target is not None and self.date_confirm_var.get()
    def _cancel_date_prompt(self):
        self.start_confirmation.clear()
        panel=self.date_prompt_panel
        self.date_prompt_panel=None
        if panel is not None and panel.winfo_exists():panel.destroy()
        if not self.engine.active and getattr(self.engine,"message",None)=="Press start hotkey again to confirm":
            self.engine.message="Ready"
        if hasattr(self,"stop_btn"):
            self.stop_btn.configure(state="normal" if self.engine.active else "disabled")
    def _confirmation_snapshot(self,target):
        if self.closing or self.modal_busy or self.smart_first is not None or self.smart_edit is not None or self.input_needs_review or not self.date_confirm_var.get() or not self._can_inject():
            return None
        if self.keyboard.foreground()!=target or not self.keyboard.is_target(target):return None
        focus=self.keyboard.focus_identity(target)
        pointer=self.keyboard.cursor_position()
        if not focus or not focus[1] or pointer is None:return None
        try:cfg=self._config();cfg.validate()
        except (ValueError,RuntimeError):return None
        text=self.text_value()
        return (target,focus,pointer,cfg,text) if text else None
    def _show_row_hint(self,target,snapshot):
        panel=tk.Toplevel(self.root,name="row_action_hint")
        panel.withdraw();panel.overrideredirect(True)
        self.date_prompt_panel=panel
        content=ttk.Frame(panel,padding=(14,8),relief="ridge",borderwidth=2)
        content.pack(fill="both",expand=True)
        key=snapshot[3].key
        label="Single Enter" if key=="Enter" else key
        if key=="Custom":label=" → ".join(snapshot[3].row_sequence)
        ttk.Label(content,text=tr(self,label),style="Section.TLabel",wraplength=320).pack(anchor="center")
        ttk.Label(content,text=start_hint_text(self.language,self.preferences.hotkeys[0]),style="Subtitle.TLabel").pack(anchor="center",pady=(3,0))
        try:
            self.keyboard.show_mouse_popup(panel)
            if self._confirmation_snapshot(target)!=snapshot:
                self._cancel_date_prompt();return False
            self.stop_btn.configure(state="normal")
            return True
        except (RuntimeError,tk.TclError):
            self._cancel_date_prompt()
            return False
    def _update_lines(self):
        value=self.text_value()
        row_count=len(value.split("\n")) if value else 0
        self.raw_total=row_count
        self.line_var.set(tr(self,f"{row_count} rows"))
        self._schedule_gutter()
        if self.closing:return
        if not value:
            self._reset_row_action()
        elif not self.row_action_manual and not self.engine.active:
            self.key_var.set(("Double Enter" if date_only_rows(value) else "Enter") if self.auto_date_var.get() else self.preferences.settings["row_action"])
    def copy_selection(self):
        if self.selected_text:
            self.root.clipboard_clear(); self.root.clipboard_append(self.selected_text)
    def copy_all(self):
        value=self.text_value()
        self.root.clipboard_clear(); self.root.clipboard_append(value)
    def select_all(self):
        self.editor.tag_add("sel","1.0","end-1c")
        self.editor.mark_set("insert","1.0")
        self.editor.focus_set()
        return "break"
    def _editor_menu(self,e):
        try:self.menu.tk_popup(e.x_root,e.y_root)
        finally:self.menu.grab_release()
    def _config(self):
        cfg=Config(key=self.key_var.get(),char_ms=int(self.char_var.get()),line_ms=int(self.delay_var.get()),countdown=int(self.count_var.get()),start_line=int(self.start_var.get()),end_line=int(self.end_var.get()),mode=self.mode_var.get(),last_key=self.last_var.get(),ignore_blank=self.blank_var.get(),trim=self.trim_var.get(),action_ms=int(self.action_var.get()),pre_ms=int(self.pre_var.get()),row_sequence=tuple(v.strip() for v in self.sequence_var.get().split(",")) if self.key_var.get()=="Custom" else ())
        validate_control_sequence(cfg.actions(),self.preferences.hotkeys)
        return cfg
    def _can_inject(self):
        return sys.platform=="win32" and self.hotkeys.stop_ready
    def _start(self,target=None):
        if self.modal_busy:return
        if self.drag_start is not None or self.smart_first is not None or self.smart_edit is not None:
            self._cancel_date_prompt();self.engine.message="Finish or cancel the current selection before starting";self._refresh_status();return
        if self.input_needs_review:
            self._cancel_date_prompt()
            self.engine.message="Previous document input retained; select new text, edit it or explicitly confirm Review first"
            self._refresh_status();return
        if not self._can_inject():
            self._cancel_date_prompt()
            self.engine.message="Windows keyboard input or emergency stop hotkey unavailable";return
        text=self.text_value()
        if not text:
            self._cancel_date_prompt()
            self.engine.message="Enter or extract some text first";self._refresh_status();return
        try:
            cfg=self._config();cfg.validate()
        except (ValueError,RuntimeError) as exc:
            self._cancel_date_prompt();self.engine.message=str(exc);self._refresh_status();return
        expected_focus=None
        if self._should_confirm_start(target):
            snapshot=self._confirmation_snapshot(target)
            if snapshot is None:
                self._cancel_date_prompt()
                self.engine.message=f"Target focus changed; press {self.preferences.hotkeys[0]} again";self._refresh_status();return
            if not self.start_confirmation.press(snapshot):
                if self.date_prompt_panel is not None:
                    self.date_prompt_panel.destroy();self.date_prompt_panel=None
                if self._show_row_hint(target,snapshot):
                    self.engine.message="Press start hotkey again to confirm"
                else:self.engine.message=f"Target focus changed; press {self.preferences.hotkeys[0]} again"
                self._refresh_status();return
            self._cancel_date_prompt()
            if self._confirmation_snapshot(target)!=snapshot:
                self.engine.message=f"Target focus changed; press {self.preferences.hotkeys[0]} again";self._refresh_status();return
            expected_focus=snapshot[1]
        else:
            self._cancel_date_prompt()
            if target is not None:
                focus=self.keyboard.focus_identity(target)
                if focus and focus[1]:expected_focus=focus
        try:self.engine.start(text,cfg,time.monotonic(),target,expected_focus=expected_focus)
        except (ValueError,RuntimeError) as exc:self.engine.message=str(exc)
        self._refresh_status()
    def start_button(self):
        if self.engine.active:
            self.engine.message=f"For the next manual row, focus target and press {self.preferences.hotkeys[0]}"
            return
        self._start()
    def stop_button(self):
        self._cancel_date_prompt();self.engine.stop(time.monotonic())
    def _handle_hotkey(self,key,foreground):
        now=time.monotonic()
        if key==10: self.stop_button()
        elif self.modal_busy:return
        elif key==8:
            if self.engine.active:
                self.engine.next_manual(now)
            elif self.keyboard.is_target(foreground):
                if foreground==self.keyboard.foreground(): self._start(foreground)
            else: self.engine.message="Focus the target first, or click Start and switch during countdown"
    def _poll(self):
        # Reset pending first press as soon as cursor, focus, settings, or text change.
        pending=self.start_confirmation.pending
        if pending is not None and not self.start_confirmation.valid(self._confirmation_snapshot(pending[0])):
            self._cancel_date_prompt()
            self.engine.message="Confirmation reset; press start hotkey again"
        # Prioritize stops if multiple hotkeys accumulated between UI ticks.
        events=[]
        try:
            while True: events.append(self.queue.get_nowait())
        except Empty: pass
        event=choose_hotkey_event(events)
        if event is not None:self._handle_hotkey(*event)
        if self.engine.active and not self._can_inject():
            self.engine.stop(time.monotonic())
            self.engine.message="Emergency stop hotkey lost; run stopped"
        self.engine.tick(time.monotonic())
        self._refresh_status()
        self.after_id=self.root.after(10,self._poll)
    def _refresh_status(self):
        e=self.engine; active=e.active
        status=f"{tr(self,e.state)}  •  {tr(self,e.message)}"
        if self.status_var.get()!=status:self.status_var.set(status)
        done,total=e.progress
        if (float(self.progress["maximum"]),float(self.progress["value"]))!=(max(1,total),done):
            self.progress.configure(maximum=max(1,total),value=done)
        raw_total=self.raw_total
        progress=tr(self,f"Source row {e.current_line} / {raw_total}  •  {done}/{total} entered • char {e.char_index}")
        if self.progress_var.get()!=progress:self.progress_var.set(progress)
        active_row=e.current_line if active else None
        run_mark=(e.state,e.row_index,e.send_attempted,len(e.records))
        if run_mark!=self.last_run_mark:
            self.last_run_mark=run_mark
            self._schedule_gutter()
        legend="✓ Keys sent   •   Blue: next   •   ! Check partial row" if e.records else self.auto_year_notice or "Click a row number to locate PDF source"
        localized=tr(self,legend)
        if self.run_legend.get()!=localized:self.run_legend.set(localized)
        if self.last_gutter_row!=active_row:
            self.last_gutter_row=active_row
            if active_row:self.editor.see(f"{active_row}.0")
            self._schedule_gutter()
        if self.last_state!=e.state:
            self.last_state=e.state
            self.status_label.configure(style="Running.State.TLabel" if active else "Stopped.State.TLabel" if e.state=="Stopped" else "State.TLabel")
            self._update_hotkey_labels()
            self._sequence_visibility()
            for widget,normal in self.setting_widgets: widget.configure(state="disabled" if active else normal)
            self._sync_date_checkbox()
            self.editor.configure(state="disabled" if active else "normal")
            self.clear_btn.configure(state="disabled" if active else "normal")
            self.open_btn.configure(state="disabled" if active else "normal")
            self.start_btn.configure(state="disabled" if active or not self._can_inject() else "normal")
            self.stop_btn.configure(state="normal" if active or self.start_confirmation.pending is not None else "disabled")
    def _save_local_settings(self):
        values={"auto_year":self.auto_year_var.get(),"auto_loupe":self.loupe_var.get(),"split_percent":self.pane_sizer.percent,"advanced_open":self.advanced_var.get(),"mode":self.mode_var.get(),"last_key":self.last_var.get(),
            "ignore_blank":self.blank_var.get(),"trim":self.trim_var.get(),
            "auto_date":self.auto_date_var.get(),"double_start":self.date_confirm_var.get(),
            "append":self.append_var.get(),"zoom":self.zoom,"selection_mode":self.selection_mode_var.get()}
        # Do not persist input text, source filename, selection or row range.
        for key,var in (("char_ms",self.char_var),("line_ms",self.delay_var),
            ("action_ms",self.action_var),("pre_ms",self.pre_var),("countdown",self.count_var)):
            try:values[key]=int(var.get())
            except (ValueError,tk.TclError):pass
        if self.row_action_manual:values["row_action"]=self.key_var.get()
        self.preferences.set_settings(values)
        self.preferences.save()
    def close(self):
        self.closing=True
        self.updates.shutdown()
        if self.notice.panel is not None:self.notice.close()
        self.search.reset();self.loupe.reset()
        if self.guide.panel is not None:self.guide.close()
        self._cancel_gutter()
        if self.pdf_gutter_pending is not None:
            try:self.root.after_cancel(self.pdf_gutter_pending)
            except tk.TclError:pass
            self.pdf_gutter_pending=None
        self._clear_smart_gesture()
        self._cancel_date_prompt()
        self.engine.stop()
        if self.after_id:
            try:self.root.after_cancel(self.after_id)
            except tk.TclError:pass
        self.hotkeys.close()
        try:self._save_local_settings()
        except (OSError,ValueError,tk.TclError) as exc:
            messagebox.showwarning(APP_TITLE,tr(self,"Could not save local settings: ")+str(exc),parent=self.root)
        if self.doc: self.doc.close()
        self.root.destroy()

def main():
    args=sys.argv[1:]
    if len(args)==5 and args[0]=="--apply-update":
        sys.exit(apply_update(args[1],args[2],args[3],int(args[4])))
    root=create_root()
    app=Application(root)
    if len(args)==2 and args[0] in ("--update-ready","--update-cleanup"):
        stage=Path(args[1]);ready=False;notice_queued=False
        def acknowledge():
            nonlocal ready
            ready=acknowledge_start(stage)
        if args[0]=="--update-ready":root.after(300,acknowledge)
        def post_notice():
            if not app.notice.show_once() and not app.closing:root.after(500,post_notice)
        def cleanup(attempt=0):
            nonlocal notice_queued
            # Never show release notes during rollback, before ACK, or while backup is retained.
            success=ready and (stage/"done").is_file() and not (stage/"backup.exe").exists()
            cleaned=cleanup_finished(stage)
            if not notice_queued and ready and (success or cleaned):
                notice_queued=True;root.after(100,post_notice)
            if not cleaned and attempt<60:root.after(1000,lambda:cleanup(attempt+1))
        root.after(1500,cleanup)
    elif args and args[0]=="--guide-smoke-test":
        root.update()
        try:
            for lang in ("en","zh"):
                app.language=lang
                app.guide.open();root.update()
                for key in app.guide.chapter_keys:
                    app.guide.show_chapter(key);root.update()
                    assert app.guide.original is not None and app.guide.photo is not None, (lang,key)
                app.guide.close()
        finally:app.close()
        return
    elif args and args[0]=="--smoke-test":
        root.after(700,app.close)
    else:
        if args:app.open_pdf(args[0])
        root.after(1000,app.updates.startup)
    root.mainloop()

if __name__=="__main__": main()
