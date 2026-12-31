import tempfile
from pathlib import Path
import tkinter as tk
import unittest
from updater import localized_notes

class GuideTests(unittest.TestCase):
    def test_release_notes_language_and_plain_text(self):
        body="## English\n<!-- pai:en -->\n### Changes\n- New guide\n<!-- pai:end -->\n## 简体中文\n<!-- pai:zh -->\n### 更新内容\n- 新增指南\n<!-- pai:end -->\n## Checksums\n123"
        self.assertEqual(localized_notes(body,"en"),("Changes\n• New guide",True))
        self.assertEqual(localized_notes(body,"zh"),("更新内容\n• 新增指南",True))
        self.assertEqual(localized_notes("Legacy notes","zh"),("Legacy notes",False))
        self.assertEqual(localized_notes("","zh"),("",False))
        self.assertEqual(localized_notes("<!-- pai:zh -->\n文本\n<!-- pai:end -->","en"),("文本",False))
    def test_guide_chapter_parity(self):
        from guide_ui import CHAPTERS,guide_chapters
        en,zh=guide_chapters("en"),guide_chapters("zh")
        self.assertEqual(len(en),len(zh))
        self.assertGreaterEqual(len(en),7)
        for e,z in zip(en,zh):
            self.assertEqual(e[0],z[0])
            self.assertNotEqual(e[1],z[1])
            self.assertNotEqual(e[2],z[2])
        self.assertEqual(set(i[0] for i in en),set(CHAPTERS))
    def test_guide_language_and_no_input_changes(self):
        from app import Application,create_root
        from workbench import Preferences
        from guide_ui import guide_chapters
        try:root=create_root()
        except tk.TclError as e:self.skipTest(str(e))
        app=None
        try:
            with tempfile.TemporaryDirectory() as temp:
                app=Application(root,Preferences(Path(temp)/"prefs.json"))
                root.geometry("880x600+10+10");root.update()
                app.replace_text("12.00\n34.50")
                for lang,display in (("zh","简体中文"),("en","English")):
                    app.language_var.set(display);app._change_language();root.update()
                    app.guide_btn.invoke();root.update()
                    g=app.guide
                    self.assertFalse(app.modal_busy)
                    self.assertEqual(str(g.panel.transient()),"")
                    self.assertIsNone(root.grab_current())
                    self.assertEqual(tuple(g.panel.resizable()),(True,True))
                    if __import__("sys").platform=="win32":
                        g.panel.state("zoomed");root.update()
                        self.assertEqual(g.panel.state(),"zoomed")
                        g.panel.state("normal");root.update()
                        g.panel.iconify();root.update()
                        self.assertEqual(g.panel.state(),"iconic")
                        g.panel.deiconify();root.update()
                    self.assertEqual(g.language,lang)
                    self.assertEqual(g.chapter_keys, [x[0] for x in guide_chapters(lang)])
                    self.assertEqual(g.reader.cget("state"), "disabled")
                    g.show_chapter("numbers");root.update()
                    self.assertIn(guide_chapters(lang)[4][1],g.reader.get("1.0","end"))
                    g.close()
                    self.assertFalse(app.modal_busy)
                    self.assertEqual(app.text_value(),"12.00\n34.50")
                app.close();app=None
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass
