"""Tk update dialog. All network and file staging run off the Tk thread."""
from queue import Queue, Empty
from threading import Thread
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
import shutil
from updater import VERSION, REPO_URL, localized_notes, check_release, stage_release, standalone, launch_helper
from i18n import translate

class UpdateUI:
    def __init__(self,app,parent):
        self.app=app;self.root=app.root;self.events=Queue()
        self.release=None;self.checking=False;self.downloading=False;self.panel=None
        self.check_status="";self.manual=False
        self.label=tk.StringVar(value=self.tr("Updates…"))
        self.button=ttk.Button(parent,textvariable=self.label,command=self.open)
        self.button.pack(side="right",padx=(5,0))
        self.poll_id=self.root.after(150,self.poll)
    def shutdown(self):
        try:self.root.after_cancel(self.poll_id)
        except tk.TclError:pass
    def tr(self,text):return translate(self.app.language,text)
    def refresh(self):
        self.label.set(self.tr("Update available" if self.release else "Updates…"))
    def startup(self):
        if self.app.preferences.settings["check_updates"]:self.check(False)
    def check(self,manual):
        if self.checking:return
        self.checking=True;self.manual=manual;self.check_status="Checking for updates…"
        self.render()
        def work():
            try:self.events.put(("checked",check_release()))
            except Exception:self.events.put(("check_error",None))
        Thread(target=work,daemon=True).start()
    def open(self,check=True):
        if self.app.closing or self.app.engine.active or self.app.modal_busy or self.app.start_confirmation.pending is not None:return
        self.app.modal_busy=True
        w=tk.Toplevel(self.root,name="updates");self.panel=w
        w.title(self.tr("Software update"));w.transient(self.root);w.resizable(True,False)
        w.protocol("WM_DELETE_WINDOW",self.close)
        frame=ttk.Frame(w,padding=16);frame.pack(fill="both",expand=True)
        self.status=tk.StringVar()
        ttk.Label(frame,textvariable=self.status,style="Section.TLabel",wraplength=410).pack(anchor="w",fill="x")
        note_frame=ttk.Frame(frame);note_frame.pack(fill="both",expand=True,pady=(8,10))
        self.notes=tk.Text(note_frame,width=53,height=8,wrap="word",font=("Segoe UI",10),state="disabled")
        scroll=ttk.Scrollbar(note_frame,orient="vertical",command=self.notes.yview)
        scroll.pack(side="right",fill="y");self.notes.pack(side="left",fill="both",expand=True)
        self.notes.configure(yscrollcommand=scroll.set)
        self.auto=tk.BooleanVar(value=self.app.preferences.settings["check_updates"])
        ttk.Checkbutton(frame,text=self.tr("Check for updates at startup"),variable=self.auto,command=self.save_option).pack(anchor="w",pady=(0,8))
        self.progress=ttk.Progressbar(frame,maximum=100,mode="determinate")
        self.progress.pack(fill="x",pady=(0,8))
        actions=ttk.Frame(frame);actions.pack(fill="x")
        self.install_btn=ttk.Button(actions,text=self.tr("Update now" if standalone() else "Open release page"),command=self.install)
        self.install_btn.pack(side="left")
        self.skip_btn=ttk.Button(actions,text=self.tr("Skip this version"),command=self.skip)
        self.skip_btn.pack(side="left",padx=5)
        self.check_btn=ttk.Button(actions,text=self.tr("Check now"),command=lambda:self.check(True))
        self.check_btn.pack(side="left",padx=5)
        self.close_btn=ttk.Button(actions,text=self.tr("Later"),command=self.close)
        self.close_btn.pack(side="right")
        w.update_idletasks()
        x=max(0,self.root.winfo_rootx()+(self.root.winfo_width()-w.winfo_width())//2)
        y=max(0,self.root.winfo_rooty()+(self.root.winfo_height()-w.winfo_height())//2)
        w.geometry(f"+{x}+{y}");w.grab_set()
        self.render()
        if check and not self.release:self.check(True)
    def save_option(self):
        self.app.preferences.set_settings({"check_updates":bool(self.auto.get())})
        try:self.app.preferences.save()
        except OSError:messagebox.showwarning("PDF Auto Input",self.tr("Could not save update preference"),parent=self.panel)
    def render(self):
        self.refresh()
        if self.panel is None:return
        r=self.release
        status=self.tr(self.check_status or ("Update available" if r else "Check for updates"))
        if r:status+=f"  v{VERSION} → {r.tag}"
        else:status+=f"  v{VERSION}"
        self.status.set(status)
        self.notes.configure(state="normal");self.notes.delete("1.0","end")
        if r:
            notes,matched=localized_notes(r.notes,self.app.language)
            if notes and not matched:
                notes=self.tr("Localized notes are not available; showing original notes.")+"\n\n"+notes
            self.notes.insert("1.0",notes or self.tr("No release notes"))
        else:self.notes.insert("1.0",self.tr("PDF processing remains offline. Only update checks contact GitHub."))
        self.notes.configure(state="disabled")
        self.install_btn.configure(state="normal" if r and not self.downloading and not self.checking else "disabled")
        self.skip_btn.configure(state="normal" if r and not self.downloading and not self.checking else "disabled")
        self.check_btn.configure(state="disabled" if self.checking or self.downloading else "normal")
        self.close_btn.configure(state="disabled" if self.downloading else "normal")
    def skip(self):
        if self.release and not self.downloading:
            self.app.preferences.set_settings({"skip_version":self.release.tag})
            try:self.app.preferences.save()
            except OSError:
                messagebox.showwarning("PDF Auto Input",self.tr("Could not save update preference"),parent=self.panel);return
            self.release=None;self.check_status="";self.close();self.refresh()
    def close(self):
        if self.downloading:return
        if self.panel is not None:
            self.panel.destroy();self.panel=None
        self.app.modal_busy=False
    def install(self):
        if not self.release or self.downloading or self.app.engine.active:return
        if not standalone():
            webbrowser.open(f"{REPO_URL}/releases/tag/{self.release.tag}");return
        if not messagebox.askokcancel(self.tr("Software update"),self.tr("Download, verify and restart? Open PDFs and unsaved input text will be cleared. Settings will be kept."),parent=self.panel):return
        self.downloading=True;self.check_status="Downloading and verifying…";self.render()
        release=self.release
        def work():
            try:
                stage=stage_release(release,lambda done,total:self.events.put(("progress",int(done*100/total))))
                self.events.put(("staged",(stage,release.digest)))
            except Exception:self.events.put(("download_error",None))
        Thread(target=work,daemon=True).start()
    def poll(self):
        if self.app.closing:return
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=="checked":
                    self.checking=False
                    self.release=value if self.manual or not value or value.tag!=self.app.preferences.settings["skip_version"] else None
                    self.check_status="Update available" if self.release else "No newer verified release"
                    # Never raise a dialog over an external accounting app or ongoing work.
                    if self.release and not self.manual and self.panel is None and self.root.focus_get() is not None and not self.app.doc and not self.app.text_value():
                        self.open(check=False)
                elif kind=="check_error":
                    self.checking=False;self.check_status="Could not check for updates"
                elif kind=="progress":
                    if self.panel:self.progress["value"]=value
                    continue
                elif kind=="staged":
                    stage,digest=value
                    try:
                        self.app._save_local_settings()
                        launch_helper(stage,digest)
                    except Exception:
                        shutil.rmtree(stage,ignore_errors=True)
                        self.downloading=False;self.check_status="Update failed; original program kept"
                    else:
                        self.app.close();return
                elif kind=="download_error":
                    self.downloading=False;self.check_status="Update failed; original program kept"
                self.render()
        except Empty:pass
        self.poll_id=self.root.after(150,self.poll)
