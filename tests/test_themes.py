import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from workbench import Preferences
from i18n import translate

class ThemeTests(unittest.TestCase):
    def test_theme_preferences(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Preferences(Path(tmp)/"prefs.json")
            self.assertEqual(p.settings["theme"],"default")
            for name in ("dark","xp","aero","default"):
                p.set_settings({"theme":name});p.save()
                self.assertEqual(Preferences(p.path).settings["theme"],name)
            p.set_settings({"theme":"invalid"})
            self.assertEqual(p.settings["theme"],"default")
    def test_location_translation(self):
        self.assertEqual(translate("zh","Click a row number to locate PDF source"),
                         "点击待输入框左侧行号定位 PDF 原文")
    def test_loupe_label_mentions_manual_hotkey(self):
        self.assertEqual(translate("zh","Auto Magnifier (or hold Alt)"),"自动放大镜（按住 Alt 亦可）")
    def test_theme_switch_preserves_capture_and_colors(self):
        from app import Application,create_root
        from tests.make_sample import AMOUNTS
        try: root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p=Preferences(Path(tmp)/"prefs.json");app=Application(root,p)
                root.geometry("880x600+10+10");root.update()
                self.assertTrue(app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf"))
                app.selection_mode_var.set("Two-point smart")
                app._commit_smart((420/612,50/792,560/612,650/792));root.update()
                self.assertTrue(app.locate_source_row(4))
                selection=app.selection;image=app.image;text=app.text_value()
                self.assertEqual(text.splitlines(),AMOUNTS)
                seen=set()
                for index,name in enumerate(("default","dark","xp","aero","default")):
                    app.theme_box.current(index%4);app._change_theme();root.update()
                    self.assertEqual(p.settings["theme"],name)
                    self.assertEqual(Preferences(p.path).settings["theme"],name)
                    self.assertEqual(app.text_value(),text)
                    self.assertEqual(app.source_row,4)
                    self.assertEqual(app.selection,selection)
                    self.assertIs(app.image,image)
                    self.assertEqual(str(app.editor.cget("background")),app.palette["field"])
                    self.assertEqual(str(app.canvas.cget("background")),app.palette["canvas"])
                    self.assertEqual(ttk.Style(root).lookup("TLabel","foreground"),app.palette["text"])
                    seen.add(str(root.cget("background")))
                    for widget in (app.theme_box,app.language_box,app.start_btn,app.stop_btn):
                        self.assertTrue(widget.winfo_ismapped())
                        self.assertLessEqual(widget.winfo_rootx()+widget.winfo_width(),root.winfo_rootx()+root.winfo_width()+2)
                self.assertEqual(len(seen),4)
                app.language_var.set("简体中文");app._change_language();root.update()
                self.assertEqual(app.page_total.cget("text"),f"/ {len(app.doc)}")
                app.theme_box.current(1);app._change_theme();root.update()
                self.assertEqual(app.theme_box.get(),"深色")
                self.assertEqual(app.text_value(),text)
                app.updates.open(check=False);root.update()
                self.assertEqual(str(app.updates.notes.cget("background")),app.palette["field"])
                app.updates.close()
                app.close();app=None
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass
