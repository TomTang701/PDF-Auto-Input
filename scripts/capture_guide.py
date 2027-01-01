"""Build language-matched help illustrations from disposable Windows GUI sessions."""
from pathlib import Path
import os
import sys
import tempfile
import time
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
import capture_feature_previews as capture
from app import Application,create_root,ZOOMS
from guide_ui import CHAPTERS,ASSET_ROOT
from i18n import translate
from tests.make_sample import AMOUNTS
from updater import Release
from workbench import Preferences

NOTES="""<!-- pai:en -->
Example update notice (synthetic release data).
- Improvements and fixes.
<!-- pai:end -->
<!-- pai:zh -->
示例更新通知（模拟发布数据）。
- 功能改进及修复。
<!-- pai:end -->"""
def main():
    assert sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("PDF_AUTO_NATIVE_CI")=="1"
    preview=ROOT/"docs"/"feature_previews";preview.mkdir(parents=True,exist_ok=True)
    for lang in ("en","zh"):
        capture.OUT=ASSET_ROOT/lang;capture.OUT.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            root=create_root();app=None
            try:
                prefs=Preferences(Path(tmp)/"prefs.json");prefs.language=lang
                app=Application(root,prefs)
                width=max(880,min(1280,root.winfo_screenwidth()-48));height=max(600,min(900,root.winfo_screenheight()-72))
                root.geometry(f"{width}x{height}+18+18");root.attributes("-topmost",True);root.lift();root.focus_force();root.update()
                assert app.open_pdf(ROOT/"samples"/"synthetic_statement.pdf");root.update()
                scale=min((app.canvas.winfo_width()-32)/app.view.width,(app.canvas.winfo_height()-32)/app.view.height)
                app.set_zoom(max((z for z in ZOOMS if z/100<=scale),default=50));root.update()
                app.selection_mode_var.set("Two-point smart");app._commit_smart((420/612,50/792,560/612,650/792))
                assert app.text_value().splitlines()==AMOUNTS
                capture.screenshot(root,"quick.png")
                assert app.locate_source_row(4);capture.screenshot(root,"selection.png")
                tr=lambda text:translate(lang,text)
                def batch_ready(w):
                    return any(isinstance(child,ttk.Button) and child.cget("text")==tr("Apply selected pages") and str(child.cget("state"))=="normal" for child in capture.descend(w))
                with patch("app.simpledialog.askstring",return_value="1-2"):
                    capture.modal_capture(root,app.batch_apply,lambda:capture.by_title(root,tr("Batch capture — review before applying")),"batch.png",ready=batch_ready)
                capture.modal_capture(root,app.open_review,lambda:capture.by_title(root,tr("Review input rows — read only")),"review.png")
                def numeric_panel():return next((w for w in root.winfo_children() if str(w).endswith(".number_generator")),None)
                def numeric_values(w):
                    for name,value in (("initial_value","1001"),("step_value","1"),("row_count","5")):
                        entry=w.nametowidget(name);entry.delete(0,"end");entry.insert(0,value)
                capture.modal_capture(root,app.generate_numbers,numeric_panel,"numbers.png",prepare=numeric_values)
                app.key_var.set("Custom");app.sequence_var.set("Enter, Tab, Down")
                capture.modal_capture(root,app.edit_sequence,lambda:capture.by_title(root,tr("Edit custom sequence")),"custom.png")
                app.key_var.set("Enter")
                app.theme_box.current(1);app._change_theme();root.update()
                capture.screenshot(root,"appearance.png")
                app.theme_box.current(0);app._change_theme();root.update()
                app.updates.release=Release(capture.sample_update_tag(),NOTES,"",123,"0"*64)
                with patch("update_ui.standalone",return_value=True):
                    app.updates.open(check=False)
                    text=app.updates.notes.get("1.0","end")
                    assert ("示例更新通知" in text)==(lang=="zh"),text
                    assert ("Example update notice" in text)==(lang=="en"),text
                    capture.screenshot(app.updates.panel,"update.png");app.updates.close()
                app.updates.release=None;app.updates.refresh()
                # Magnifier is a real canvas overlay during a scrolled high-zoom selection.
                app.selection_mode_var.set("Free rectangle");app.set_zoom(150)
                app.canvas.xview_moveto(.4);app.canvas.yview_moveto(.15);root.update()
                # Center the demonstration on a visible numeric glyph, not blank space.
                points=[]
                for glyph in app.view.glyphs:
                    if not glyph.text.isdigit() or glyph.cx<420:continue
                    x=round(app.margin+glyph.cx*app.image_size[0]/app.view.width-app.canvas.canvasx(0))
                    y=round(app.margin+glyph.cy*app.image_size[1]/app.view.height-app.canvas.canvasy(0))
                    if 90<x<app.canvas.winfo_width()-15 and 80<y<app.canvas.winfo_height()-25:
                        points.append((x,y))
                assert points,"No visible amount digits for high-zoom demonstration"
                x,y=min(points,key=lambda p:abs(p[1]-app.canvas.winfo_height()/2))
                app.select_begin(SimpleNamespace(x=x-32,y=y-24,state=0));root.update()
                app.select_move(SimpleNamespace(x=x,y=y,state=0));app.loupe.render_now();root.update()
                from pdf_tools import lens_image
                from PIL import ImageStat
                source=app.loupe.cached if app.loupe.cached is not None else app.preview_image
                sample=lens_image(source,app.loupe.request[2],app.image_size,(180,126))
                assert max(ImageStat.Stat(sample).stddev)>5,"Magnifier illustration must contain visible text"
                assert app.canvas.find_withtag("loupe")
                capture.screenshot(root,"loupe.png");app.cancel_smart_gesture()
                assert not app.canvas.find_withtag("loupe")
                app.search.toggle();app.search.query.set("Example transaction");app.search.start()
                deadline=time.monotonic()+6
                while app.search.busy and time.monotonic()<deadline:root.update();time.sleep(.01)
                assert len(app.search.results)==24 and app.canvas.find_withtag("search-match")
                capture.screenshot(root,"search.png");app.search.hide()
                capture.capture_prompt(app,root,"run.png")
                root.deiconify();root.attributes("-topmost",True);root.lift();root.focus_force();root.update()
                # Capture the real explicit date-year tool, with synthetic values only.
                app.replace_text("12/31\n1/2\n2/29\n12/25/2025\n$12.34")
                def year_panel():return next((w for w in root.winfo_children() if str(w).endswith(".date_year")),None)
                def year_values(w):
                    field=w.nametowidget("year");field.delete(0,"end");field.insert(0,"2026")
                    if lang=="zh":
                        position=w.nametowidget("position");position.current(1);position.event_generate("<<ComboboxSelected>>")
                    assert "2" in w.nametowidget("summary").cget("text")
                    assert ("2026/12/31" if lang=="zh" else "12/31/2026") in w.nametowidget("summary").cget("text")
                capture.modal_capture(root,app.complete_years,year_panel,"date-year.png",prepare=year_values,finish=lambda w:w.nametowidget("apply").invoke())
                assert app.text_value()==("2026/12/31\n2026/1/2" if lang=="zh" else "12/31/2026\n1/2/2026")+"\n2/29\n12/25/2025\n$12.34"
                # Capture real automatic completion against a synthetic PDF without years.
                from reportlab.pdfgen import canvas
                dates=Path(tmp)/"synthetic_month_day.pdf"
                pdf=canvas.Canvas(str(dates),pagesize=(612,792))
                pdf.setFont("Helvetica-Bold",12);pdf.drawString(50,752,"Date");pdf.drawString(165,752,"Description")
                pdf.setFont("Helvetica",11)
                for i,value in enumerate(("12/30","12/31","1/2","1/3","1/4","1/5","01/06/2025")):
                    pdf.drawString(50,730-25*i,value);pdf.drawString(165,730-25*i,f"Example transaction {i+1:02d}")
                pdf.save()
                assert app.open_pdf(dates)
                app.set_zoom(75);app.canvas.xview_moveto(0);app.canvas.yview_moveto(0);root.update()
                app.selection_mode_var.set("Two-point smart");app.auto_year_check.invoke()
                app.append_var.set(False)
                app._commit_smart((45/612,50/792,140/612,228/792));root.update()
                expected=("2026/12/30" if lang=="zh" else "12/30/2026")
                assert app.text_value().startswith(expected),(lang,app.text_value())
                assert app.auto_year_notice and app.source_map.lookup(app.text_value(),1)
                capture.OUT=preview;capture.screenshot(root,f"auto-year-{lang}.png");capture.OUT=ASSET_ROOT/lang
                # Test all actual help assets, using the same reader linked from the toolbar.
                assert set(p.stem for p in capture.OUT.glob("*.png"))==set(CHAPTERS)
                root.attributes("-topmost",False);app.guide.open();app.guide.panel.lift();app.guide.panel.focus_force();root.update()
                for key in app.guide.chapter_keys:
                    app.guide.show_chapter(key);root.update()
                    assert app.guide.photo is not None,(lang,key)
                app.guide.show_chapter("selection");root.update()
                capture.OUT=preview;capture.screenshot(app.guide.panel,f"guide-{lang}.png")
                app.guide.close()
                assert app.notice.show_once()
                capture.screenshot(app.notice.panel,f"update-notice-{lang}.png")
                app.notice.close()
                assert app.notice.show_once() and app.notice.panel is None
            finally:
                if app:app.close()
                else:root.destroy()
    print("Created both language-specific offline guide image sets and verified every chapter",flush=True)
if __name__=="__main__":main()
