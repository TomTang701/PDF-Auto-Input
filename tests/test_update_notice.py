import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from updater import VERSION
from workbench import Preferences
from update_notice import claim_once,notice_text

class NoticeTests(unittest.TestCase):
    def test_notice_claim_once_per_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Preferences(Path(tmp)/"prefs.json")
            self.assertEqual(p.settings["last_notice_version"],"")
            self.assertTrue(claim_once(p,"0.9.1"))
            self.assertFalse(claim_once(Preferences(p.path),"0.9.1"))
            self.assertTrue(claim_once(Preferences(p.path),"0.9.2"))
            self.assertFalse(claim_once(Preferences(p.path),"0.9.2"))
    def test_localized_notice(self):
        self.assertIn("搜索完整性",notice_text("zh"))
        self.assertNotIn("Search completeness",notice_text("zh"))
        self.assertIn("Search completeness",notice_text("en"))
        self.assertNotIn("搜索完整性",notice_text("en"))
    def test_notice_open_guide_and_once(self):
        from app import Application,create_root
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p=Preferences(Path(tmp)/"prefs.json");p.language="zh";app=Application(root,p);root.update()
                self.assertIsNone(app.notice.panel)
                app.modal_busy=True;self.assertFalse(app.notice.show_once());app.modal_busy=False
                self.assertTrue(app.notice.show_once());root.update()
                self.assertTrue(app.modal_busy)
                self.assertIn("更新",app.notice.panel.title())
                self.assertEqual(Preferences(p.path).settings["last_notice_version"],"v"+VERSION)
                app.notice.open_guide();root.update()
                self.assertIsNone(app.notice.panel);self.assertIsNotNone(app.guide.panel)
                app.guide.close();self.assertTrue(app.notice.show_once())
                self.assertIsNone(app.notice.panel)
                app.close();app=None
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass
