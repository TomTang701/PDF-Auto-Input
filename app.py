"""PDF Auto Input - local Tk desktop application."""
from __future__ import annotations
from pathlib import Path
from queue import Queue, Empty
import math
import sys
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import ImageTk
from pdf_extract import PDFDocument, normalize_selection
from input_engine import Controller, Config, KEYS, ACTIVE, PRIMITIVE_KEYS
from win_input import WindowsKeyboard, Hotkeys
from workbench import combine_text, parse_page_range, BatchSession, BatchPage, BatchResult, review_rows, Preferences, HOTKEY_CHOICES, validate_hotkeys, date_only_rows

APP_TITLE="PDF Auto Input v0.2.3"
MARGIN=16
ZOOMS=(50,75,100,125,150,175,200,250,300)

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
    def __init__(self,root):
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
        self.image_size=(0,0)
        self.selection=None
        self.selected_text=""
        self.drag_start=None
        self.rect_id=None
        self.queue=Queue()
        self.keyboard=WindowsKeyboard()
        self.engine=Controller(self.keyboard)
        self.preferences=Preferences()
        self.hotkeys=Hotkeys(self.queue,self.preferences.hotkeys)
        self.modal_busy=False
        self.input_needs_review=False
        self.row_action_manual=False
        self.date_prompted=False
        self.date_accepted=False
        self.date_prompt_after=None
        self.gutter_pending=None
        self.closing=False
        self.last_gutter_row=None
        self.after_id=None
        self.last_state=None
        self.raw_total=0
        self.dnd=bool(getattr(root,"_dnd_available",False))
        self._setup_style()
        self._create_widgets()
        self._register_drop()
        root.protocol("WM_DELETE_WINDOW",self.close)
        self._refresh_status()
        self._poll()
    def _setup_style(self):
        style=ttk.Style(self.root)
        if "vista" in style.theme_names(): style.theme_use("vista")
        style.configure("Title.TLabel",font=("Segoe UI",17,"bold"))
        style.configure("Subtitle.TLabel",foreground="#4b5563")
        style.configure("State.TLabel",font=("Segoe UI",10,"bold"),foreground="#0f766e")
        style.configure("Section.TLabel",font=("Segoe UI",11,"bold"))
    def _create_widgets(self):
        root=self.root
        heading=ttk.Frame(root,padding=(14,10))
        heading.pack(fill="x")
        ttk.Label(heading,text=APP_TITLE,style="Title.TLabel").pack(side="left")
        ttk.Label(heading,text="  •  Select PDF text, review, then type into another app",style="Subtitle.TLabel").pack(side="left",padx=(6,0))
        self.hotkey_btn=ttk.Button(heading,text="Hotkeys…",command=self.edit_hotkeys)
        self.hotkey_btn.pack(side="right")
        pane=ttk.Panedwindow(root,orient="horizontal")
        pane.pack(fill="both",expand=True,padx=12,pady=(0,8))
        left=ttk.Frame(pane,padding=(0,0,6,0))
        right=ttk.Frame(pane,padding=(6,0,0,0))
        pane.add(left,weight=3)
        pane.add(right,weight=2)
        toolbar=ttk.Frame(left); toolbar.pack(fill="x",pady=(0,6))
        self.open_btn=ttk.Button(toolbar,text="Open PDF…",command=self.open_dialog)
        self.open_btn.pack(side="left")
        self.prev_btn=ttk.Button(toolbar,text="‹",width=3,command=lambda:self.goto(self.index-1))
        self.prev_btn.pack(side="left",padx=(8,2))
        self.page_var=tk.StringVar(value="1")
        self.page_entry=ttk.Entry(toolbar,textvariable=self.page_var,width=5,justify="center")
        self.page_entry.pack(side="left")
        self.page_entry.bind("<Return>",self.go_page)
        self.page_total=ttk.Label(toolbar,text="/ 0")
        self.page_total.pack(side="left",padx=3)
        self.next_btn=ttk.Button(toolbar,text="›",width=3,command=lambda:self.goto(self.index+1))
        self.next_btn.pack(side="left")
        ttk.Button(toolbar,text="−",width=3,command=lambda:self.change_zoom(-1)).pack(side="left",padx=(12,2))
        self.zoom_var=tk.StringVar(value="100%")
        self.zoom_box=ttk.Combobox(toolbar,textvariable=self.zoom_var,values=[f"{z}%" for z in ZOOMS],state="readonly",width=6)
        self.zoom_box.pack(side="left")
        self.zoom_box.bind("<<ComboboxSelected>>",lambda _:self.set_zoom(int(self.zoom_var.get().rstrip("%"))))
        ttk.Button(toolbar,text="+",width=3,command=lambda:self.change_zoom(1)).pack(side="left",padx=(2,0))
        capturebar=ttk.Frame(left); capturebar.pack(fill="x",pady=(0,6))
        self.append_var=tk.BooleanVar(value=False)
        self.append_btn=ttk.Checkbutton(capturebar,text="Append selections",variable=self.append_var)
        self.append_btn.pack(side="left")
        self.batch_btn=ttk.Button(capturebar,text="Apply selection to pages…",command=self.batch_apply)
        self.batch_btn.pack(side="right")
        prev_frame=ttk.Frame(left); prev_frame.pack(fill="both",expand=True)
        prev_frame.rowconfigure(0,weight=1); prev_frame.columnconfigure(0,weight=1)
        self.canvas=tk.Canvas(prev_frame,bg="#dfe4ea",highlightthickness=0,cursor="crosshair")
        self.canvas.grid(row=0,column=0,sticky="nsew")
        ys=ttk.Scrollbar(prev_frame,orient="vertical",command=self.canvas.yview); ys.grid(row=0,column=1,sticky="ns")
        xs=ttk.Scrollbar(prev_frame,orient="horizontal",command=self.canvas.xview); xs.grid(row=1,column=0,sticky="ew")
        self.canvas.configure(xscrollcommand=xs.set,yscrollcommand=ys.set)
        self.canvas.create_text(32,36,text="Open or drop a PDF file here.",anchor="nw",fill="#374151",font=("Segoe UI",13))
        self.canvas.bind("<ButtonPress-1>",self.select_begin)
        self.canvas.bind("<B1-Motion>",self.select_move)
        self.canvas.bind("<ButtonRelease-1>",self.select_end)
        self.canvas.bind("<MouseWheel>",lambda e:self._wheel(e,False))
        self.canvas.bind("<Shift-MouseWheel>",lambda e:self._wheel(e,True))
        self.canvas.bind("<Button-4>",lambda e:self.canvas.yview_scroll(-3,"units"))
        self.canvas.bind("<Button-5>",lambda e:self.canvas.yview_scroll(3,"units"))
        leftfooter=ttk.Frame(left); leftfooter.pack(fill="x",pady=(7,0))
        self.pdf_status=tk.StringVar(value="No document • Drag a rectangle over a text column")
        ttk.Label(leftfooter,textvariable=self.pdf_status,wraplength=490).pack(side="left",fill="x",expand=True)
        self.copy_selection_btn=ttk.Button(leftfooter,text="Copy selection",command=self.copy_selection)
        self.copy_selection_btn.pack(side="right")

        textbar=ttk.Frame(right); textbar.pack(fill="x",pady=(0,6))
        ttk.Label(textbar,text="Input text",style="Section.TLabel").pack(side="left")
        self.clear_btn=ttk.Button(textbar,text="Clear",width=6,command=lambda:self.replace_text(""))
        self.clear_btn.pack(side="right")
        ttk.Button(textbar,text="Copy",width=6,command=self.copy_all).pack(side="right",padx=(0,4))
        ttk.Button(textbar,text="Select all",width=9,command=self.select_all).pack(side="right",padx=(0,4))
        self.review_btn=ttk.Button(textbar,text="Review",command=self.open_review)
        self.review_btn.pack(side="right",padx=(0,4))
        self.undo_btn=ttk.Button(textbar,text="Undo",width=6,command=self.undo_input)
        self.undo_btn.pack(side="right",padx=(0,4))
        text_frame=ttk.Frame(right); text_frame.pack(fill="both",expand=True)
        text_frame.rowconfigure(0,weight=1); text_frame.columnconfigure(1,weight=1)
        self.editor=tk.Text(text_frame,wrap="none",font=("Consolas",11),undo=True,bg="#ffffff",fg="#1f2937",insertbackground="#111827",padx=8,pady=8)
        self.gutter=tk.Canvas(text_frame,width=48,bg="#f1f5f9",highlightthickness=0)
        self.gutter.grid(row=0,column=0,sticky="ns")
        self.editor.grid(row=0,column=1,sticky="nsew")
        ty=ttk.Scrollbar(text_frame,orient="vertical",command=self.editor.yview); ty.grid(row=0,column=2,sticky="ns")
        tx=ttk.Scrollbar(text_frame,orient="horizontal",command=self.editor.xview); tx.grid(row=1,column=1,sticky="ew")
        def yscroll(first,last):
            ty.set(first,last)
            self._schedule_gutter()
        self.editor.configure(yscrollcommand=yscroll,xscrollcommand=tx.set)
        self.editor.bind("<Configure>",lambda e:self._schedule_gutter(),add="+")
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
        ttk.Label(right,textvariable=self.line_var,style="Subtitle.TLabel").pack(fill="x",pady=(4,8))
        presetbar=ttk.Frame(right);presetbar.pack(fill="x",pady=(0,5))
        ttk.Label(presetbar,text="Preset",style="Subtitle.TLabel").pack(side="left")
        self.preset_var=tk.StringVar(value="Choose preset…")
        self.preset_box=ttk.Combobox(presetbar,state="readonly",textvariable=self.preset_var,values=list(self.preferences.choices()),width=24)
        self.preset_box.pack(side="left",fill="x",expand=True,padx=5)
        self.preset_box.bind("<<ComboboxSelected>>",self.apply_profile)
        self.save_profile_btn=ttk.Button(presetbar,text="Save preset…",command=self.save_profile)
        self.save_profile_btn.pack(side="right")
        options=ttk.Labelframe(right,text="Input settings",padding=9)
        options.pack(fill="x")
        self.key_var=tk.StringVar(value="Enter")
        self.mode_var=tk.StringVar(value="Automatic")
        self.char_var=tk.StringVar(value="30")
        self.delay_var=tk.StringVar(value="200")
        self.action_var=tk.StringVar(value="200")
        self.pre_var=tk.StringVar(value="0")
        self.sequence_var=tk.StringVar(value="Enter, Enter")
        self.count_var=tk.StringVar(value="3")
        self.start_var=tk.StringVar(value="1")
        self.last_var=tk.BooleanVar(value=True)
        self.blank_var=tk.BooleanVar(value=False)
        self.trim_var=tk.BooleanVar(value=False)
        self.auto_date_var=tk.BooleanVar(value=True)
        self.date_confirm_var=tk.BooleanVar(value=True)
        self.setting_widgets=[(self.preset_box,"readonly"),(self.save_profile_btn,"normal"),(self.hotkey_btn,"normal"),(self.append_btn,"normal"),(self.batch_btn,"normal"),(self.review_btn,"normal"),(self.undo_btn,"normal")]
        def combo(row,col,label,var,vals,width=13):
            ttk.Label(options,text=label).grid(row=row,column=col,sticky="w",padx=(0,6),pady=4)
            widget=ttk.Combobox(options,state="readonly",textvariable=var,values=vals,width=width)
            widget.grid(row=row,column=col+1,sticky="ew",pady=4,padx=(0,8))
            self.setting_widgets.append((widget,"readonly"))
            return widget
        def spin(row,col,label,var,lo,hi):
            ttk.Label(options,text=label).grid(row=row,column=col,sticky="w",padx=(0,6),pady=4)
            w=ttk.Spinbox(options,textvariable=var,from_=lo,to=hi,width=8)
            w.grid(row=row,column=col+1,sticky="ew",pady=4,padx=(0,8))
            self.setting_widgets.append((w,"normal"))
        self.row_action_box=combo(0,0,"After each row",self.key_var,KEYS)
        self.row_action_box.bind("<<ComboboxSelected>>",self._manual_row_action)
        combo(0,2,"Mode",self.mode_var,("Automatic","Manual"),10)
        spin(1,0,"Char delay (ms)",self.char_var,0,1000)
        spin(1,2,"Row delay (ms)",self.delay_var,0,5000)
        spin(2,0,"Countdown (s)",self.count_var,0,10)
        spin(2,2,"Start row",self.start_var,1,1000000)
        spin(3,0,"Key gap (ms)",self.action_var,0,5000)
        spin(3,2,"Before row (ms)",self.pre_var,0,5000)
        self.seq_label=ttk.Label(options,text="Custom keys")
        self.seq_label.grid(row=4,column=0,sticky="w",pady=3)
        self.seq_entry=ttk.Entry(options,textvariable=self.sequence_var)
        self.seq_entry.grid(row=4,column=1,columnspan=3,sticky="ew",pady=3,padx=(0,8))
        self.key_var.trace_add("write",lambda *_:self._sequence_visibility())
        self._sequence_visibility()
        for row,var,label in [(5,self.last_var,"Apply row action after final row"),(6,self.blank_var,"Ignore blank rows"),(7,self.trim_var,"Trim leading and trailing whitespace")]:
            widget=ttk.Checkbutton(options,text=label,variable=var)
            widget.grid(row=row,column=0,columnspan=4,sticky="w",pady=2)
            self.setting_widgets.append((widget,"normal"))
        self.auto_date_check=ttk.Checkbutton(options,text="Auto Double Enter for date rows",variable=self.auto_date_var,command=self._toggle_date_suggestion)
        self.auto_date_check.grid(row=8,column=0,columnspan=4,sticky="w",pady=2)
        self.setting_widgets.append((self.auto_date_check,"normal"))
        self.date_confirm_check=ttk.Checkbutton(options,text="Confirm before switching (date popup)",variable=self.date_confirm_var,command=self._toggle_date_suggestion)
        self.date_confirm_check.grid(row=9,column=0,columnspan=4,sticky="w",padx=(22,0),pady=2)
        self._sync_date_checkbox()
        options.columnconfigure(1,weight=1); options.columnconfigure(3,weight=1)
        ttk.Label(right,text="Key gap applies between row keys. Custom: Enter, Down, Tab, NumPad Down, NumPad 2. Num Lock OFF for NumPad Down; ON for NumPad 2.",wraplength=450,style="Subtitle.TLabel").pack(fill="x",pady=(7,4))
        actions=ttk.Frame(right); actions.pack(fill="x",pady=(4,4))
        self.start_btn=ttk.Button(actions,text="Start  F8",command=self.start_button)
        self.stop_btn=ttk.Button(actions,text="Stop  F10",command=self.stop_button)
        for w in (self.start_btn,self.stop_btn): w.pack(side="left",fill="x",expand=True,padx=(0,5))
        self.progress=ttk.Progressbar(right,mode="determinate",maximum=1)
        self.progress.pack(fill="x",pady=(4,0))
        status=ttk.Frame(root,padding=(12,6)); status.pack(fill="x")
        self.status_var=tk.StringVar(value="Ready")
        ttk.Label(status,textvariable=self.status_var,style="State.TLabel").pack(side="left")
        self.progress_var=tk.StringVar(value="Row 0 / 0")
        ttk.Label(status,textvariable=self.progress_var).pack(side="right")
        self.help_var=tk.StringVar(value="F8 Start / Next   •   F10 Stop   •   Review synthetic data first")
        ttk.Label(root,textvariable=self.help_var,padding=(12,0,12,8),style="Subtitle.TLabel",wraplength=1100).pack(fill="x")
        self._update_hotkey_labels()
        self._schedule_gutter()
    def _sequence_visibility(self):
        if self.key_var.get()=="Custom":
            self.seq_label.grid();self.seq_entry.grid()
            self.seq_entry.configure(state="disabled" if self.engine.active else "normal")
        else:
            self.seq_label.grid_remove();self.seq_entry.grid_remove()
    def _update_hotkey_labels(self):
        start,stop=self.preferences.hotkeys
        self.start_btn.configure(text=f"Start  {start}")
        self.stop_btn.configure(text=f"Stop  {stop}")
        msg=f"{start} Start / Next   •   {stop} Stop"
        if self.hotkeys.errors:msg+=" • "+" | ".join(self.hotkeys.errors)
        if not self.dnd:msg+=" • Drag-and-drop unavailable; use Open PDF"
        if sys.platform!="win32":msg="Preview only on this OS — Windows is required for keyboard input and hotkeys."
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
    def _redraw_gutter(self):
        if not self.editor.winfo_exists():return
        self.gutter.delete("all")
        width=max(48, 13+len(str(max(1,self.raw_total)))*9)
        if int(float(self.gutter.cget("width")))!=width:self.gutter.configure(width=width)
        line=int(self.editor.index("@0,0").split(".")[0])
        end=int(self.editor.index("end-1c").split(".")[0])
        current=self.engine.current_line if self.engine.active else None
        while line<=end:
            info=self.editor.dlineinfo(f"{line}.0")
            if info is None:break
            y=info[1]+info[3]/2
            if line==current:
                self.gutter.create_rectangle(0,info[1],width,info[1]+info[3],fill="#d0f0e9",outline="")
            self.gutter.create_text(width-7,y,text=str(line),anchor="e",font=("Consolas",10),fill="#0f766e" if line==current else "#64748b")
            line+=1
    def batch_apply(self):
        if self.engine.active or self.modal_busy or not self.doc or not self.selection:
            self.pdf_status.set("Select a rectangle before applying it to pages")
            return
        self.modal_busy=True
        session=None
        try:
            start=min(self.index+2,len(self.doc))
            default=f"{start}-{len(self.doc)}"
            value=simpledialog.askstring(APP_TITLE,f"Apply this rectangle to pages (1–{len(self.doc)}). Use 1-5,8. Review each page before applying.",initialvalue=default,parent=self.root)
            if value is None:return
            indices=parse_page_range(value,len(self.doc))
            session=BatchSession(self.path,self.selection,(self.view.width,self.view.height))
            details=[];chosen=set();accept=False;pending=None
            w=tk.Toplevel(self.root);w.title("Batch capture — review before applying");w.geometry("800x480")
            w.transient(self.root);w.grab_set()
            status=tk.StringVar(value=f"Reading 0 of {len(indices)} pages")
            ttk.Label(w,textvariable=status,padding=10,style="Section.TLabel").pack(fill="x")
            bar=ttk.Progressbar(w,maximum=len(indices),mode="determinate")
            bar.pack(fill="x",padx=10,pady=3)
            ttk.Label(w,text="Review page counts and previews. Select only the desired rows of this page list; skipped pages never contribute text.",padding=8,wraplength=750).pack(fill="x")
            table=ttk.Frame(w,padding=(10,0,10,0));table.pack(fill="both",expand=True)
            table.columnconfigure(0,weight=1);table.rowconfigure(0,weight=1)
            tree=ttk.Treeview(table,columns=("page","rows","status","preview"),show="headings",selectmode="extended")
            for col,label,width in (("page","Page",60),("rows","Rows",60),("status","Status",205),("preview","First / last value",350)):
                tree.heading(col,text=label);tree.column(col,width=width,stretch=col=="preview")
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
                    status.set("Select at least one successful page.")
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
                    status.set(f"Ready: {valid} selectable pages; {len(details)-valid} skipped. Review before applying.")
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
                tree.insert("","end",iid=str(page.page),values=(page.page,page.rows,page.status,preview))
                bar.configure(value=len(details))
                status.set(f"Reading {len(details)} of {len(indices)} pages")
                pending=w.after(1,step)
            w.protocol("WM_DELETE_WINDOW",cancel)
            pending=w.after(1,step)
            self.root.wait_window(w)
            if accept:
                result=BatchResult(details);text=result.selected_text(chosen)
                self.replace_text(combine_text(self.text_value(),text,self.append_var.get()),new_batch=not self.append_var.get())
                self.pdf_status.set(f"Batch: {len(text.splitlines())} rows from {sum(p.page in chosen and bool(p.text) for p in details)} pages; Undo restores prior text")
            else:self.pdf_status.set("Batch cancelled; original input unchanged")
        except Exception as exc:
            if self.root.winfo_exists():messagebox.showerror(APP_TITLE,str(exc),parent=self.root)
        finally:
            if session:session.close()
            self.modal_busy=False
    def open_review(self):
        if self.engine.active:return
        rows,total,count=review_rows(self.text_value())
        if not rows:
            self.pdf_status.set("No input rows to review")
            return
        self.modal_busy=True
        w=tk.Toplevel(self.root);w.title("Review input rows — read only");w.geometry("840x550")
        w.transient(self.root);w.grab_set()
        try:
            ttk.Label(w,text=f"{len(rows)} rows • {count} recognized amount rows • amount subtotal: {total:,f}",padding=10,style="Section.TLabel").pack(fill="x")
            ttk.Label(w,text="Repeated values and non-amount text are informational. No original text is changed. Subtotal includes recognized amount rows only.",padding=(10,0,10,8),wraplength=810).pack(fill="x")
            frame=ttk.Frame(w,padding=(10,0,10,8));frame.pack(fill="both",expand=True)
            frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
            tree=ttk.Treeview(frame,columns=("line","text","amount","note"),show="headings")
            for col,title,width in (("line","Row",65),("text","Raw text",330),("amount","Recognized amount",150),("note","Review note",180)):
                tree.heading(col,text=title);tree.column(col,width=width,anchor="w",stretch=col in ("text","note"))
            tree.grid(row=0,column=0,sticky="nsew")
            sy=ttk.Scrollbar(frame,orient="vertical",command=tree.yview);sy.grid(row=0,column=1,sticky="ns")
            sx=ttk.Scrollbar(frame,orient="horizontal",command=tree.xview);sx.grid(row=1,column=0,sticky="ew")
            tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
            for row in rows:tree.insert("","end",values=(row.line,row.raw,"" if row.amount is None else str(row.amount),row.note))
            def confirm():
                self.input_needs_review=False
                self.pdf_status.set("Existing input confirmed for use")
                w.destroy()
            if self.input_needs_review:
                ttk.Button(w,text="Use reviewed input from previous document",command=confirm).pack(pady=(0,5))
            ttk.Button(w,text="Close",command=w.destroy).pack(pady=(0,8))
            self.root.wait_window(w)
        finally:self.modal_busy=False
    def apply_profile(self,_=None):
        if self.engine.active:return
        profile=self.preferences.choices().get(self.preset_var.get())
        if profile:
            self._manual_row_action()
            self.key_var.set(profile["key"]);self.char_var.set(str(profile["char_ms"]));self.delay_var.set(str(profile["line_ms"]))
            self.action_var.set(str(profile.get("action_ms",200)));self.pre_var.set(str(profile.get("pre_ms",0)))
            self.sequence_var.set(", ".join(profile.get("row_sequence") or ("Enter","Enter")))
    def save_profile(self):
        if self.engine.active:return
        self.modal_busy=True
        try:
            name=simpledialog.askstring(APP_TITLE,"Name this input preset (key sequence and delays only):",parent=self.root)
            if not name:return
            if name.strip() in self.preferences.profiles and not messagebox.askyesno(APP_TITLE,"Replace the existing preset?",parent=self.root):return
            config=self._config();config.validate()
            self.preferences.save_profile(name,{"key":config.key,"char_ms":config.char_ms,"line_ms":config.line_ms,"action_ms":config.action_ms,"pre_ms":config.pre_ms,"row_sequence":list(config.row_sequence)})
            self.preferences.save()
            self.preset_box.configure(values=list(self.preferences.choices()));self.preset_var.set(name.strip())
        except (ValueError,OSError) as exc:messagebox.showerror(APP_TITLE,str(exc),parent=self.root)
        finally:self.modal_busy=False
    def edit_hotkeys(self):
        if self.engine.active:return
        self.modal_busy=True
        w=tk.Toplevel(self.root);w.title("Global hotkeys");w.transient(self.root);w.grab_set()
        choices=[]
        try:
            for index,(label,key) in enumerate(zip(("Start / Next","Emergency stop"),self.preferences.hotkeys)):
                ttk.Label(w,text=label,padding=8).grid(row=index,column=0,sticky="w")
                var=tk.StringVar(value=key);choices.append(var)
                ttk.Combobox(w,textvariable=var,values=HOTKEY_CHOICES,state="readonly",width=8).grid(row=index,column=1,padx=8,pady=4)
            def save():
                try:
                    keys=validate_hotkeys([v.get() for v in choices])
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
                except (ValueError,OSError) as exc:messagebox.showerror(APP_TITLE,str(exc),parent=w)
            ttk.Button(w,text="Apply",command=save).grid(row=3,column=0,padx=8,pady=8)
            ttk.Button(w,text="Cancel",command=w.destroy).grid(row=3,column=1,padx=8,pady=8)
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
                messagebox.showerror(APP_TITLE,str(exc),parent=self.root)
                return "refuse_drop"
        for widget in (self.root,self.canvas):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>",dropped)
    def open_dialog(self):
        if self.engine.active: return
        path=filedialog.askopenfilename(filetypes=[("PDF files","*.pdf"),("All files","*.*")],parent=self.root)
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
            messagebox.showerror(APP_TITLE,f"Could not open PDF: {exc}",parent=self.root)
            return
        if self.doc: self.doc.close()
        self.doc,self.view=new_doc,new_view
        self.path=Path(path)
        self.index=0; self.selection=None; self.selected_text=""
        self.editor.edit_modified(False)
        self.input_needs_review=bool(self.text_value()) and not self.append_var.get()
        self._display_image(image,reset=True)
        if self.input_needs_review:
            self.pdf_status.set("Previous input retained. Select new text or use Review to confirm it before typing.")
        return True
    def goto(self,index):
        if not self.doc or self.engine.active: return
        if not 0<=index<len(self.doc):
            self.page_var.set(str(self.index+1)); return
        try:
            self.view=self.doc.page(index)
            image=self.view.render(self.zoom/100)
        except Exception as exc:
            messagebox.showerror(APP_TITLE,str(exc),parent=self.root)
            try: self.view=self.doc.page(self.index)
            except Exception: self.view=None
            self.page_var.set(str(self.index+1)); return
        self.index=index
        self.selection=None; self.selected_text=""
        self._display_image(image,reset=True)
    def go_page(self,_=None):
        try: self.goto(int(self.page_var.get())-1)
        except ValueError: self.page_var.set(str(self.index+1))
    def set_zoom(self,zoom):
        if self.engine.active:
            self.zoom_var.set(f"{self.zoom}%"); return
        if not self.view:
            self.zoom=zoom; self.zoom_var.set(f"{zoom}%"); return
        try: image=self.view.render(zoom/100)
        except Exception as exc:
            self.zoom_var.set(f"{self.zoom}%")
            messagebox.showwarning(APP_TITLE,str(exc),parent=self.root); return
        self.zoom=zoom; self.zoom_var.set(f"{zoom}%")
        self._display_image(image,reset=False)
    def change_zoom(self,d):
        pos=ZOOMS.index(self.zoom)
        self.set_zoom(ZOOMS[max(0,min(len(ZOOMS)-1,pos+d))])
    def _display_image(self,image,reset):
        old_x,old_y=self.canvas.xview()[0],self.canvas.yview()[0]
        self.image=ImageTk.PhotoImage(image,master=self.root)
        self.canvas.delete("all")
        self.image_size=image.size
        w,h=image.size
        self.canvas.create_image(MARGIN,MARGIN,image=self.image,anchor="nw")
        self.canvas.configure(scrollregion=(0,0,w+2*MARGIN,h+2*MARGIN))
        self.canvas.xview_moveto(0 if reset else old_x); self.canvas.yview_moveto(0 if reset else old_y)
        self.page_var.set(str(self.index+1)); self.page_total.configure(text=f"/ {len(self.doc)}")
        self.pdf_status.set(f"{self.path.name} • "+("Drag over the text column" if self.view.has_text else "No selectable text layer on this page. OCR is not used."))
        self.rect_id=None
        self._draw_selection()
    def _draw_selection(self):
        if self.rect_id: self.canvas.delete(self.rect_id)
        self.rect_id=None
        if self.selection:
            l,t,r,b=self.selection; w,h=self.image_size
            self.rect_id=self.canvas.create_rectangle(MARGIN+l*w,MARGIN+t*h,MARGIN+r*w,MARGIN+b*h,outline="#0d9488",width=2,dash=(5,2))
    def _wheel(self,event,horizontal):
        count=max(1,abs(event.delta)//120)
        direction=-count*3 if event.delta>0 else count*3
        if horizontal:self.canvas.xview_scroll(direction,"units")
        else:self.canvas.yview_scroll(direction,"units")
        return "break"
    def _point(self,e):
        return self.canvas.canvasx(e.x),self.canvas.canvasy(e.y)
    def select_begin(self,e):
        if not self.view or self.engine.active: return
        self.drag_start=self._point(e)
        self.selection=None
        self._draw_selection()
    def select_move(self,e):
        if self.drag_start is None or self.engine.active: return
        self.selection=normalize_selection((*self.drag_start,*self._point(e)),(MARGIN,MARGIN),self.image_size)
        self._draw_selection()
    def select_end(self,e):
        if self.drag_start is None or self.engine.active: return
        self.select_move(e); self.drag_start=None
        if self.selection:
            l,t,r,b=self.selection
            if (r-l)*self.image_size[0]<3 or (b-t)*self.image_size[1]<3:
                self.selection=None; self.selected_text=""; self._draw_selection(); return
            try: self.selected_text=self.view.extract(self.selection)
            except Exception as exc:
                messagebox.showerror(APP_TITLE,str(exc),parent=self.root); return
            if self.selected_text:self.replace_text(combine_text(self.text_value(),self.selected_text,self.append_var.get()),new_batch=not self.append_var.get())
            count=len(self.selected_text.split("\n")) if self.selected_text else 0
            self.pdf_status.set(f"Selection: {count} rows • "+("Review extracted values on the right" if count else "No text in this rectangle; existing input retained"))
    def text_value(self): return self.editor.get("1.0","end-1c")
    def replace_text(self,value,new_batch=True):
        if self.engine.active:return
        self.input_needs_review=False
        old=self.text_value()
        if value==old:return
        if (new_batch and old) or not value:self._reset_row_action()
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
    def undo_input(self):
        if self.engine.active:return
        try:self.editor.edit_undo()
        except tk.TclError:return
        self._update_lines()
    def _text_changed(self,_=None):
        if self.editor.edit_modified():
            self.input_needs_review=False
            self.editor.edit_modified(False)
            self._update_lines()
    def _cancel_date_prompt(self):
        if self.date_prompt_after is not None:
            try:self.root.after_cancel(self.date_prompt_after)
            except tk.TclError:pass
            self.date_prompt_after=None
    def _reset_row_action(self):
        self._cancel_date_prompt()
        self.row_action_manual=False
        self.date_prompted=False
        self.date_accepted=False
        if self.key_var.get()!="Enter":
            self.key_var.set("Enter")
            self.preset_var.set("Choose preset…")
    def _sync_date_checkbox(self):
        self.date_confirm_check.configure(state="normal" if self.auto_date_var.get() and not self.engine.active else "disabled")
    def _toggle_date_suggestion(self):
        if self.engine.active:return
        self._sync_date_checkbox()
        self._reset_row_action()
        self._update_lines()
    def _manual_row_action(self,_=None):
        self._cancel_date_prompt()
        self.row_action_manual=True
    def _paste_new_batch(self,_=None):
        # A paste replacing the entire editor is a fresh input batch.
        selected=self.editor.tag_ranges("sel")
        if selected and self.editor.compare(selected[0],"==","1.0") and self.editor.compare(selected[-1],">=","end-1c"):
            self._reset_row_action()
    def _ask_date_action(self):
        # Do not steal focus from a destination app if the user has already left.
        if self.root.focus_displayof() is None:return False
        dialog=tk.Toplevel(self.root)
        dialog.title("Date rows detected")
        dialog.transient(self.root)
        dialog.resizable(False,False)
        answer=False
        frame=ttk.Frame(dialog,padding=16);frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="All non-empty rows are valid dates.\nChoose the row action.",justify="left").pack(anchor="w",pady=(0,12))
        buttons=ttk.Frame(frame);buttons.pack(fill="x")
        def choose(double):
            nonlocal answer
            answer=double
            dialog.destroy()
        single=ttk.Button(buttons,text="Single Enter",command=lambda:choose(False))
        single.pack(side="left",fill="x",expand=True,padx=(0,6))
        ttk.Button(buttons,text="Double Enter",command=lambda:choose(True)).pack(side="left",fill="x",expand=True)
        dialog.protocol("WM_DELETE_WINDOW",lambda:choose(False))
        dialog.bind("<Escape>",lambda e:choose(False))
        dialog.update_idletasks()
        x=self.root.winfo_rootx()+(self.root.winfo_width()-dialog.winfo_reqwidth())//2
        y=self.root.winfo_rooty()+(self.root.winfo_height()-dialog.winfo_reqheight())//2
        dialog.geometry(f"+{max(0,x)}+{max(0,y)}")
        dialog.grab_set()
        single.focus_set()
        self.root.wait_window(dialog)
        return answer
    def _suggest_date_action(self):
        self.date_prompt_after=None
        if self.engine.active or self.modal_busy or self.row_action_manual or self.date_prompted or not self.auto_date_var.get() or not self.date_confirm_var.get():return
        if not date_only_rows(self.text_value()):return
        self.date_prompted=True
        self.modal_busy=True
        try:
            self.date_accepted=self._ask_date_action()
            self.key_var.set("Double Enter" if self.date_accepted else "Enter")
        finally:self.modal_busy=False
    def _update_lines(self):
        value=self.text_value()
        row_count=len(value.split("\n")) if value else 0
        self.raw_total=row_count
        self.line_var.set(f"{row_count} rows • Data remains unchanged unless you enable a cleanup option")
        self._schedule_gutter()
        self._cancel_date_prompt()
        if self.closing:return
        if not value:
            self._reset_row_action()
        elif self.auto_date_var.get() and not self.row_action_manual and not self.engine.active:
            dates=date_only_rows(value)
            if not self.date_confirm_var.get():
                self.key_var.set("Double Enter" if dates else "Enter")
            elif self.date_prompted:
                self.key_var.set("Double Enter" if dates and self.date_accepted else "Enter")
            elif dates:
                # Debounce typing/pasting so partial edits do not interrupt entry.
                self.date_prompt_after=self.root.after(400,self._suggest_date_action)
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
        return Config(key=self.key_var.get(),char_ms=int(self.char_var.get()),line_ms=int(self.delay_var.get()),countdown=int(self.count_var.get()),start_line=int(self.start_var.get()),mode=self.mode_var.get(),last_key=self.last_var.get(),ignore_blank=self.blank_var.get(),trim=self.trim_var.get(),action_ms=int(self.action_var.get()),pre_ms=int(self.pre_var.get()),row_sequence=tuple(v.strip() for v in self.sequence_var.get().split(",")) if self.key_var.get()=="Custom" else ())
    def _can_inject(self):
        return sys.platform=="win32" and self.hotkeys.stop_ready
    def _start(self,target=None):
        self._cancel_date_prompt()
        if self.input_needs_review:
            self.engine.message="Previous document input retained; select new text, edit it or explicitly confirm Review first"
            self._refresh_status()
            return
        if not self._can_inject():
            self.engine.message="Windows keyboard input or emergency stop hotkey unavailable"
            return
        try: self.engine.start(self.text_value(),self._config(),time.monotonic(),target)
        except (ValueError,RuntimeError) as exc:
            self.engine.message=str(exc)
        self._refresh_status()
    def start_button(self):
        if self.engine.active:
            self.engine.message=f"For the next manual row, focus target and press {self.preferences.hotkeys[0]}"
            return
        self._start()
    def stop_button(self): self.engine.stop(time.monotonic())
    def _handle_hotkey(self,key,foreground):
        now=time.monotonic()
        if key==10: self.engine.stop(now)
        elif self.modal_busy:return
        elif key==8:
            if self.engine.active:
                self.engine.next_manual(now)
            elif self.keyboard.is_target(foreground):
                if foreground==self.keyboard.foreground(): self._start(foreground)
            else: self.engine.message="Focus the target first, or click Start and switch during countdown"
    def _poll(self):
        # Prioritize stops if multiple hotkeys accumulated between UI ticks.
        events=[]
        try:
            while True: events.append(self.queue.get_nowait())
        except Empty: pass
        if any(key==10 for key,_ in events):
            self.engine.stop(time.monotonic())
        else:
            for key,window in events: self._handle_hotkey(key,window)
        if self.engine.active and not self._can_inject():
            self.engine.stop(time.monotonic())
            self.engine.message="Emergency stop hotkey lost; run stopped"
        self.engine.tick(time.monotonic())
        self._refresh_status()
        self.after_id=self.root.after(10,self._poll)
    def _refresh_status(self):
        e=self.engine; active=e.active
        self.status_var.set(f"{e.state}  •  {e.message}")
        done,total=e.progress
        self.progress.configure(maximum=max(1,total),value=done)
        raw_total=self.raw_total
        self.progress_var.set(f"Source row {e.current_line} / {raw_total}  •  {done}/{total} entered • char {e.char_index}")
        active_row=e.current_line if active else None
        if self.last_gutter_row!=active_row:
            self.last_gutter_row=active_row
            if active_row:self.editor.see(f"{active_row}.0")
            self._schedule_gutter()
        if self.last_state!=e.state:
            self.last_state=e.state
            self._update_hotkey_labels()
            self._sequence_visibility()
            for widget,normal in self.setting_widgets: widget.configure(state="disabled" if active else normal)
            self._sync_date_checkbox()
            self.editor.configure(state="disabled" if active else "normal")
            self.clear_btn.configure(state="disabled" if active else "normal")
            self.open_btn.configure(state="disabled" if active else "normal")
            self.start_btn.configure(state="disabled" if active or not self._can_inject() else "normal")
            self.stop_btn.configure(state="normal" if active else "disabled")
    def close(self):
        self.closing=True
        self._cancel_gutter()
        self._cancel_date_prompt()
        self.engine.stop()
        if self.after_id:
            try:self.root.after_cancel(self.after_id)
            except tk.TclError:pass
        self.hotkeys.close()
        if self.doc: self.doc.close()
        self.root.destroy()

def main():
    root=create_root()
    app=Application(root)
    if len(sys.argv)>1 and sys.argv[1]!="--smoke-test":
        app.open_pdf(sys.argv[1])
    if "--smoke-test" in sys.argv:
        root.after(700,app.close)
    root.mainloop()

if __name__=="__main__": main()
