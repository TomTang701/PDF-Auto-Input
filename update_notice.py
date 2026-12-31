"""One-time post-upgrade release summary, entirely local and language matched."""
import tkinter as tk
from tkinter import ttk
from i18n import translate
from updater import VERSION,version_tuple

NOTES={
 "en":("Correct PDF text spacing: adjacent narrow glyphs such as 11 are preserved without inserted spaces.",
       "The automatic magnifier label now explains that holding Alt also activates the preview.",
       "Expanded regression tests cover repeated digits, real spaces, adjacent columns, and multiple zoom levels."),
 "zh":("修复 PDF 字符间距：连续的窄字符（如 11）不再被误插入空格。",
       "自动放大镜旁新增提示，说明也可按住 Alt 手动触发。",
       "增加重复数字、真实空格、相邻列及多种缩放比例的回归测试。"),
}
def notice_text(language):
    return "\n\n".join("• "+line for line in NOTES["zh" if language=="zh" else "en"])

def claim_once(preferences,version):
    if not version_tuple(version):return False
    tag="v"+version.removeprefix("v")
    if preferences.settings["last_notice_version"]==tag:return False
    preferences.set_settings({"last_notice_version":tag})
    try:preferences.save()
    except OSError:pass # Still one notice in this process; normal launches never show it.
    return True

class UpdateNotice:
    def __init__(self,app):
        self.app=app;self.root=app.root;self.panel=None
    def tr(self,s):return translate(self.app.language,s)
    def show_once(self):
        # Only the verified post-update startup calls this automatically.
        if self.app.closing:return True
        if self.panel is not None or self.app.preferences.settings["last_notice_version"]=="v"+VERSION:return True
        if self.app.modal_busy or self.app.engine.active:return False
        if not claim_once(self.app.preferences,VERSION):return True
        self.app.modal_busy=True
        w=tk.Toplevel(self.root,name="update_notice");self.panel=w
        w.title(self.tr("What's new")+f" · v{VERSION}")
        w.transient(self.root);w.resizable(False,False)
        frame=ttk.Frame(w,padding=18);frame.pack(fill="both",expand=True)
        ttk.Label(frame,text=self.tr("Update completed")+f"  ·  v{VERSION}",style="Title.TLabel").pack(anchor="w",pady=(0,10))
        ttk.Label(frame,text=notice_text(self.app.language),wraplength=430,justify="left").pack(anchor="w",fill="x")
        bar=ttk.Frame(frame);bar.pack(fill="x",pady=(15,0))
        ttk.Button(bar,text=self.tr("User guide"),command=self.open_guide).pack(side="left")
        ttk.Button(bar,text=self.tr("Close"),command=self.close).pack(side="right")
        w.protocol("WM_DELETE_WINDOW",self.close);w.bind("<Escape>",lambda _:self.close())
        w.update_idletasks()
        x=max(0,min(self.root.winfo_screenwidth()-w.winfo_width(),self.root.winfo_rootx()+(self.root.winfo_width()-w.winfo_width())//2))
        y=max(0,min(self.root.winfo_screenheight()-w.winfo_height()-60,self.root.winfo_rooty()+(self.root.winfo_height()-w.winfo_height())//2))
        w.geometry(f"+{x}+{y}");w.grab_set()
        return True
    def close(self):
        w=self.panel;self.panel=None
        if w is not None and w.winfo_exists():w.destroy()
        self.app.modal_busy=False
    def open_guide(self):
        self.close();self.app.guide.open()
