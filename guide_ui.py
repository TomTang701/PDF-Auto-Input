"""Offline, bilingual, read-only quick guide. Assets are real synthetic-data UI captures."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from i18n import translate
from updater import VERSION

ASSET_ROOT=Path(__file__).resolve().parent/"guide_assets"
# (English title, English body, Chinese title, Chinese body), fixed order.
CHAPTERS={
"quick":(
 "1. Quick start",
 "Open a text-based PDF, select a single column, and review the extracted rows in the input pane. You can also paste text directly.\n\nChoose the row action and input mode before starting. Test with synthetic data in Notepad first; no PDF or input content is uploaded.",
 "1. 快速开始",
 "打开带有文字层的 PDF，框选单列，在待输入区核对每一行。也可以直接粘贴多行文字。\n\n录入前选择换行操作和录入模式。建议先用合成数据在记事本测试；程序不会上传 PDF 或录入内容。"),
"selection":(
 "2. Select and locate",
 "Free rectangle: drag around a column. Two-point smart: click the two opposite corners; drag handles or the interior to refine it. The × closes the selection, not the extracted text. An amber edge advisory means a character or excluded smart token may have been cut; refine the rectangle or review the original. It is not an error and never inserts or removes text.\n\nClick a row number on the LEFT edge of the input editor (right pane) to locate and highlight that exact PDF source. Editing or undoing text clears the source links instead of guessing.",
 "2. 框选与原文定位",
 "自由框选：拖动矩形覆盖目标列。两点智能框选：点击两个对角点；拖动手柄或矩形内部调整，× 关闭选区但保留已提取文字。琥珀色边缘提示意味着字符或未选中的智能词组可能被截断，请调整选区或核对原文；不会自动修改文字。\n\n点击待输入框左侧的行号，跳转并高亮 PDF 对应原文。手工编辑或撤销后清除来源映射，避免错误定位。"),
"batch":(
 "3. Multiple pages and templates",
 "Select a column on a representative page. Apply selection to pages… accepts a range such as 1-5,8. Review the page preview and select only valid pages before applying. Different page sizes and empty captures are skipped.\n\nAppend next page reuses the current rectangle on the next compatible page. Templates save geometry and input settings, not document data. Check that each page really has the same layout.",
 "3. 跨页提取与模板",
 "先在代表性页面选中目标列，点击「批量应用选区…」，输入 1-5,8 等页码。核对逐页预览，再选择有效页面确认。尺寸不同或无文字的页面会跳过。\n\n「追加下一页」复用当前矩形，模板仅保存选区几何与录入设置，不保存文件内容。页面布局仍需人工核对。"),
"review":(
 "4. Review input safely",
 "Review opens a read-only list of rows. Choose Auto, Dates, Amounts or Text; inspect recognized values, possible repeats and source pages. The amount subtotal counts recognized amounts only.\n\nReview never changes the original strings. Correct data in the editor yourself; use Undo if necessary. The visual row numbers are not copied into the input.",
 "4. 校对录入数据",
 "点击「校对」打开只读列表，选择自动识别、日期、金额或文本；核对识别值、可能的重复项及原文页码。金额小计只统计已识别的金额。\n\n校对不会修改原始字符串。需要更正时在待输入框手工编辑，必要时撤销。显示的行号不会被复制进数据。"),
"numbers":(
 "5. Generate numbers",
 "Click Generate numbers… and set the initial value, increment, and number of rows. For example, 1001 / 1 / 5 produces 1001–1005, one per row. Negative and decimal increments are supported.\n\nGeneration replaces the editor content and resets the input range. Undo restores it. It does not start sending keys.",
 "5. 自动生成数字",
 "点击「生成数字…」，输入起始值、递增值及行数。例如 1001 / 1 / 5 生成 1001 至 1005，每行一个数字。支持负数与小数递增。\n\n生成将替换当前待输入文字并重置行范围，撤销可还原。不会自动开始录入。"),
"custom":(
 "6. Row actions and custom keys",
 "Choose Single Enter, Double Enter, Tab, Down, None, or Custom. For Custom, open Edit sequence… and click Add, then press one key; repeat for each key. Reorder or remove actions and save.\n\nSet a key gap for chained actions. Press the stop hotkey to interrupt a run. Date-only input can automatically select Double Enter when enabled; you can still change it manually.",
 "6. 换行操作与自定义键",
 "可选单回车、双回车、Tab、向下、无操作或自定义。选择自定义后点击「编辑序列…」，每点击添加后按一个键，重复添加；可上下移动或删除已有操作，最后保存。\n\n连续按键可设间隔；终止快捷键可中断录入。启用日期列自动双回车后，日期内容自动选择双回车，仍可手动修改。"),
"run":(
 "7. Start, confirm and stop",
 "Focus the target application's first editable field. Default F8: first press shows the actual row action next to the pointer; press again without moving the mouse to start. Move the pointer or press F10 to cancel. The start and stop hotkeys can be changed.\n\nAutomatic mode sends all rows; manual mode sends one next row per start press during the run. Switching the target window or unexpectedly changing the destination field during a text row stops input. Deliberate row-action navigation may change focus. After an interrupted row, inspect the destination before choosing Start row.",
 "7. 开始、确认与终止",
 "点击目标程序的第一个录入位置。默认按 F8 第一次显示鼠标旁的当前换行方式，保持鼠标不动再次按 F8 开始。移动鼠标或按 F10 可取消。快捷键可自行修改。\n\n自动模式连续录入；手动模式运行中每按一次开始键录入下一行。切换目标窗口或一行输入途中意外切换输入框会终止；主动换行按键仍可切换焦点。中断后检查目标程序，手动设置正确起始行。"),
"appearance":(
 "8. Appearance and preferences",
 "Choose Default (light), Dark, Windows XP or Windows 7 from the top bar. The classic palettes are inspired by those systems, not actual old Windows runtimes. Only the application's appearance changes, not PDF colors or captured data.\n\nDrag the pane divider; Advanced settings reveals timing and cleanup options. Language, theme, split and validated settings are remembered. PDF paths and input text are not stored.",
 "8. 主题与本地设置",
 "顶部可切换默认（浅色）、深色、Windows XP、Windows 7 主题。复古主题是模拟配色，并不代表支持旧版 Windows。切换仅改变程序外观，不改变 PDF 原文或提取数据。\n\n可拖动分栏比例，展开高级设置查看更多间隔和清理选项。语言、主题、比例与有效设置会记忆；PDF 路径和输入文字不会保存。"),
"update":(
 "9. Software updates",
 "Updates… → Check now checks the official GitHub release. A verified newer release shows notes in your selected language when available. Updates are optional, and ordinary extraction works offline.\n\nFor standalone EXE, choose Update now and confirm. The downloaded file is verified; the old EXE is backed up until the replacement starts. Save any unsaved text first, because PDFs and input are cleared when the program restarts. Folder-portable and source builds use the release page. A successful EXE update shows the new-features summary once at restart.",
 "9. 软件更新",
 "「更新… → 立即检查」查询官方 GitHub 发布版本。若有经过验证的新版本，优先使用当前语言显示更新说明。更新是可选项，正常提取功能可离线使用。\n\n单文件 EXE 选择「立即更新」并确认；下载后校验文件，原文件备份至新程序成功启动。请先保存待输入内容，重启后 PDF 与暂存录入内容会清除。文件夹便携版和源码版通过发布页手动更新。独立 EXE 成功更新并重启后首次显示新功能说明。"),
 "loupe":(
 "10. Selection magnifier",
 "The Auto Magnifier checkbox shows a magnified view beside the pointer only during selection or handle adjustment at every supported zoom. Hold Alt to preview before the first click or when automatic display is off. The red crosshair marks the real pointer position.\n\nRelease Alt, finish the selection, press Esc, or move outside the PDF to hide it. The original PDF coordinates and extracted data never change. Turn off Auto Magnifier to disable automatic display.",
 "10. 框选局部放大镜",
 "勾选自动放大镜时，在任意支持的缩放比例下进行框选或调整手柄，鼠标旁显示局部放大画面。按住 Alt 可在第一次点击前或关闭自动放大镜时手动预览。红色十字表示真实鼠标位置。\n\n松开 Alt、完成框选、按 Esc 或移出 PDF 即隐藏；原始 PDF 坐标及录入数据不变。取消自动放大镜后仍可按 Alt 手动使用。"),
 "search":(
 "11. Find text across pages",
 "Choose Find… in the PDF toolbar (or Ctrl+F), enter a keyword, then press Enter or Find. The application searches the existing text layer across pages and outlines the current match in purple. Use the arrows or Enter/Shift+Enter to navigate.\n\nClose × to clear search highlights. No OCR, no automatic copying and no changes to the extracted input. A large document is searched one page at a time; rare unreadable pages or a result limit are indicated.",
 "11. PDF 全文搜索",
 "点击 PDF 工具栏的「搜索…」或按 Ctrl+F，输入关键词后回车或点击搜索。程序跨页匹配原始文字层，当前结果用紫色边框高亮。用左右箭头、回车或 Shift+回车切换结果。\n\n点击 × 清除搜索高亮，不使用 OCR，不自动复制或修改待录入文本。较大文档逐页搜索；若页面读取失败或达到结果上限，会显示提示。"),
 "date-year":(
 "12. Add missing years",
 "Select Add year… above the input editor, choose a four-digit year (the current year is pre-filled), and select year last (default) or year first. Check the count and example before clicking Complete, or click Save settings without altering text. For 2026, 12/31 becomes 12/31/2026 or 2026/12/31.\n\nOnly complete rows containing a valid US M/D date are changed. Full dates, invalid dates (including Feb 29 in a non-leap year), amounts, blank rows, and other text remain unchanged. Undo restores the previous text. Input range and manual action settings are kept; automatic date detection still applies. Like an ordinary edit, source links are cleared. No typing starts automatically.\n\nAuto year (beside Add year…) is off by default. Enable it to apply your saved settings instantly after capturing or pasting a whole, valid date-only batch with at least one missing year. A mixed or invalid batch stays unchanged, including Feb 29 for a non-leap year. Ordinary editing and F8 never convert text. PDF source links and raw Copy selection are retained. Undo removes the automatic years first. Settings persist locally.",
 "12. 补全年份",
 "在待输入框上方点击「补全年份…」，选择四位年份（默认当前年份）及年份后置（默认）或前置，确认修改行数和示例后点击「补全」，或点击「保存设置」而不改动文字。例如选择 2026 年时，12/31 可变成 12/31/2026 或 2026/12/31。\n\n仅整行有效的美式月/日日期会被修改。完整日期、无效日期（含平年 2 月 29 日）、金额、空行和其他文字不变，可撤销。保留录入范围和手动换行设置，自动日期判定仍有效。与普通编辑一样，清除原文行链接；不会自动录入。\n\n「补全年份…」旁的自动补全默认关闭。启用后，仅当新框选或整行粘贴的批次全是有效日期且至少一行缺年份时，按保存的年份和位置立即补全。混有其他文字或无效日期的批次（包括平年 2 月 29 日）保持原样；逐字编辑或按 F8 不触发。保留 PDF 原文链接与复制选区原文；撤销可先移除自动补全的年份。设置保存在本地。"),
}
def guide_chapters(lang):
    i=2 if lang=="zh" else 0
    return tuple((key,values[i],values[i+1]) for key,values in CHAPTERS.items())

class GuideUI:
    def __init__(self,app):
        self.app=app;self.root=app.root;self.panel=None;self.pending=None
        self.photo=None;self.original=None;self.chapter_keys=[];self.language="en"
        self.current=0
    def tr(self,msg):return translate(self.language,msg)
    def open(self):
        if self.panel is not None:
            self.panel.deiconify();self.panel.lift();self.panel.focus_set();return
        if self.app.closing or self.app.engine.active or self.app.modal_busy or self.app.start_confirmation.pending is not None:return
        self.language=self.app.language
        self.chapters=guide_chapters(self.language);self.chapter_keys=[x[0] for x in self.chapters]
        w=tk.Toplevel(self.root,name="user_guide");self.panel=w
        w.title(self.tr("User guide")+f" · v{VERSION}")
        # Normal toplevel with native minimize/maximize controls; no grab.
        w.resizable(True,True)
        ww=min(1020,max(650,self.root.winfo_screenwidth()-70));hh=min(750,max(420,self.root.winfo_screenheight()-150))
        x=max(0,(self.root.winfo_screenwidth()-ww)//2);y=max(0,(self.root.winfo_screenheight()-50-hh)//2)
        w.geometry(f"{ww}x{hh}+{x}+{y}");w.minsize(580,420);w.protocol("WM_DELETE_WINDOW",self.close)
        frame=ttk.Frame(w,padding=10);frame.pack(fill="both",expand=True)
        self.heading=ttk.Label(frame,text=self.tr("User guide")+f"  ·  v{VERSION}",style="Title.TLabel");self.heading.pack(anchor="w",pady=(0,8))
        body=ttk.Frame(frame);body.pack(fill="both",expand=True)
        nav=ttk.Frame(body);nav.pack(side="left",fill="y",padx=(0,8))
        self.contents_label=ttk.Label(nav,text=self.tr("Contents"),style="Section.TLabel");self.contents_label.pack(anchor="w",pady=(0,4))
        self.menu=tk.Listbox(nav,width=22 if self.language=="zh" else 31,height=12,exportselection=False,activestyle="dotbox",
                             font=("Segoe UI",10),borderwidth=1,highlightthickness=0)
        self.menu.pack(fill="y",expand=True)
        for _,title,_ in self.chapters:self.menu.insert("end",title)
        self.menu.bind("<<ListboxSelect>>",self._on_choice)
        area=ttk.Frame(body);area.pack(side="left",fill="both",expand=True)
        self.reader=tk.Text(area,wrap="word",font=("Segoe UI",11),padx=12,pady=9,relief="flat",width=1,
                            cursor="arrow",state="disabled",takefocus=True)
        scroll=ttk.Scrollbar(area,orient="vertical",command=self.reader.yview);scroll.pack(side="right",fill="y")
        self.reader.pack(side="left",fill="both",expand=True);self.reader.configure(yscrollcommand=scroll.set)
        p=self.app.palette
        self.reader.tag_configure("title",font=("Segoe UI",16,"bold"),foreground=p["title"],spacing3=12)
        self.reader.tag_configure("body",spacing1=2,spacing3=4)
        self.reader.tag_configure("caption",font=("Segoe UI",9),foreground=p["muted"],spacing1=8)
        self.reader.bind("<Configure>",self._schedule_resize)
        footer=ttk.Frame(frame);footer.pack(fill="x",pady=(8,0))
        self.prev=ttk.Button(footer,text=self.tr("Previous chapter"),command=lambda:self.show_chapter(self.current-1));self.prev.pack(side="left")
        self.next=ttk.Button(footer,text=self.tr("Next chapter"),command=lambda:self.show_chapter(self.current+1));self.next.pack(side="left",padx=5)
        self.counter=ttk.Label(footer,text="");self.counter.pack(side="left",padx=10)
        self.close_btn=ttk.Button(footer,text=self.tr("Close"),command=self.close);self.close_btn.pack(side="right")
        w.bind("<Escape>",lambda _:self.close())
        w.update_idletasks();w.lift()
        self.show_chapter(0);self.refresh()
    def refresh(self):
        if self.panel is None:return
        lang_changed=self.language!=self.app.language
        self.language=self.app.language
        p=self.app.palette
        self.panel.configure(background=p["bg"])
        self.reader.configure(background=p["field"],foreground=p["text"],
                              selectbackground=p["select"],selectforeground=p["select_text"])
        self.menu.configure(background=p["field"],foreground=p["text"],selectbackground=p["select"],selectforeground=p["select_text"])
        self.reader.tag_configure("title",foreground=p["title"])
        self.reader.tag_configure("caption",foreground=p["muted"])
        self.panel.title(self.tr("User guide")+f" · v{VERSION}")
        self.heading.configure(text=self.tr("User guide")+f"  ·  v{VERSION}")
        self.contents_label.configure(text=self.tr("Contents"))
        self.prev.configure(text=self.tr("Previous chapter"));self.next.configure(text=self.tr("Next chapter"))
        self.close_btn.configure(text=self.tr("Close"))
        if lang_changed:
            self.chapters=guide_chapters(self.language)
            self.menu.configure(width=22 if self.language=="zh" else 31)
            self.menu.delete(0,"end")
            for _,title,_ in self.chapters:self.menu.insert("end",title)
            self.show_chapter(self.current)
    def _on_choice(self,_=None):
        selected=self.menu.curselection()
        if selected and selected[0]!=self.current:self.show_chapter(selected[0])
    def show_chapter(self,chapter):
        index=self.chapter_keys.index(chapter) if isinstance(chapter,str) else int(chapter)
        if self.panel is None or not 0<=index<len(self.chapters):return
        self.current=index;self.menu.selection_clear(0,"end");self.menu.selection_set(index);self.menu.see(index)
        key,_,_=self.chapters[index];self.original=None
        try:
            with Image.open(ASSET_ROOT/self.language/(key+".png")) as im:self.original=im.convert("RGB")
        except (OSError,ValueError):pass
        self._render()
        self.prev.configure(state="normal" if index else "disabled")
        self.next.configure(state="normal" if index+1<len(self.chapters) else "disabled")
        self.counter.configure(text=f"{index+1} / {len(self.chapters)}")
    def _schedule_resize(self,_=None):
        if self.panel is not None and self.pending is None:self.pending=self.root.after(120,self._resize)
    def _resize(self):
        self.pending=None
        if self.panel is not None:self._render(keep_scroll=True)
    def _render(self,keep_scroll=False):
        reader=self.reader;first=reader.yview()[0] if keep_scroll else 0
        _,title,body=self.chapters[self.current]
        reader.configure(state="normal");reader.delete("1.0","end")
        reader.insert("end",title+"\n","title");reader.insert("end",body+"\n","body")
        self.photo=None
        if self.original is not None:
            width=max(150,reader.winfo_width()-35)
            original=self.original
            scale=min(1,width/original.width)
            preview=original.resize((max(1,round(original.width*scale)),max(1,round(original.height*scale))),Image.Resampling.LANCZOS)
            self.photo=ImageTk.PhotoImage(preview,master=reader)
            reader.insert("end","\n");reader.image_create("end",image=self.photo)
            reader.insert("end","\n"+self.tr("Actual interface with synthetic example data.")+"\n","caption")
        else:reader.insert("end","\n"+self.tr("Screenshot unavailable in this build.")+"\n","caption")
        reader.configure(state="disabled");reader.yview_moveto(first)
    def close(self):
        if self.pending is not None:
            try:self.root.after_cancel(self.pending)
            except tk.TclError:pass
            self.pending=None
        w=self.panel;self.panel=None
        if w is not None and w.winfo_exists():w.destroy()
        self.photo=None;self.original=None
