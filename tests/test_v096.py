"""Automatic year completion: consent, whole batches, exact source mapping and undo."""
import tempfile
import unittest
from pathlib import Path

class AutomaticYearRows(unittest.TestCase):
    def test_automatic_completion_only_accepts_whole_valid_date_batch(self):
        from workbench import auto_complete_date_years
        examples=("1/2\n$12.50","1/2\n2/29","1/2\n13/1","1/2\n02/30/2025","1/2\n31/12","12/25/2025\n\n","")
        for text in examples:
            with self.subTest(text=text):
                self.assertEqual(auto_complete_date_years(text,"2027"),(text,0))
        self.assertEqual(auto_complete_date_years(" 12/31 \n2025-1-1\n\n01/02","2026"),(" 12/31/2026 \n2025-1-1\n\n01/02/2026",2))
        self.assertEqual(auto_complete_date_years("2/29\n1/2","2028","before"),("2028/2/29\n2028/1/2",2))

    def test_auto_year_preferences_default_validation_and_reload(self):
        from workbench import Preferences
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"preferences.json"
            prefs=Preferences(path)
            self.assertIs(prefs.settings["auto_year"],False)
            self.assertEqual(prefs.settings["date_year"],"")
            self.assertEqual(prefs.settings["date_year_position"],"after")
            prefs.set_settings({"auto_year":True,"date_year":"2026","date_year_position":"before"})
            prefs.set_settings({"auto_year":"true","date_year":"0000","date_year_position":"invalid"})
            prefs.save();updated=Preferences(path)
            self.assertIs(updated.settings["auto_year"],True)
            self.assertEqual(updated.settings["date_year"],"2026")
            self.assertEqual(updated.settings["date_year_position"],"before")
            self.assertNotIn("invalid",path.read_text())

class AutoYearEditor(unittest.TestCase):
    def test_editor_batch_method_exists(self):
        from app import Application
        self.assertTrue(callable(getattr(Application,"_auto_date_batch",None)))

    def test_gui_capture_paste_setting_undo_and_mapping(self):
        import tkinter as tk
        from app import create_root,Application
        from datetime import date
        from reportlab.pdfgen import canvas
        from workbench import Preferences
        from types import SimpleNamespace
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"dates.pdf";prefs=Preferences(Path(tmp)/"prefs.json")
                c=canvas.Canvas(str(path),pagesize=(300,400))
                for i,text in enumerate(("12/31","1/2","1/3/2025")):
                    c.drawString(30,350-i*30,text);c.drawString(170,350-i*30,"$12.34")
                c.save()
                app=Application(root,prefs);root.geometry("880x600+10+10");root.update()
                self.assertFalse(app.auto_year_var.get())
                self.assertTrue(app.auto_year_check.winfo_ismapped())
                self.assertEqual(app.year_btn.master,app.auto_year_check.master)
                def configure(panel):
                    field=panel.nametowidget("year")
                    self.assertEqual(field.get(),str(date.today().year))
                    field.delete(0,"end");field.insert(0,"2026")
                    position=panel.nametowidget("position");position.current(1)
                    position.event_generate("<<ComboboxSelected>>")
                    self.assertEqual(str(panel.nametowidget("apply").cget("state")),"disabled")
                    panel.nametowidget("save").invoke()
                failures=[]
                def driver():
                    try:configure(root.nametowidget("date_year"))
                    except BaseException as exc:
                        failures.append(exc)
                        root.nametowidget("date_year").destroy()
                root.after(30,driver)
                timeout=root.after(4000,lambda:root.nametowidget("date_year").destroy())
                try:app.year_btn.invoke()
                finally:root.after_cancel(timeout)
                if failures:raise failures[0]
                self.assertEqual(app.text_value(),"")
                self.assertEqual(prefs.settings["date_year"],"2026")
                self.assertEqual(prefs.settings["date_year_position"],"before")
                app.auto_year_check.invoke();root.update()
                self.assertTrue(app.auto_year_var.get())
                self.assertTrue(app.open_pdf(path))
                app.selection_mode_var.set("Two-point smart")
                app._commit_smart((.05,.06,.40,.245));root.update()
                self.assertEqual(app.text_value(),"2026/12/31\n2026/1/2")
                self.assertEqual(app.selected_text,"12/31\n1/2")
                self.assertTrue(app.source_map.lookup(app.text_value(),1))
                self.assertIn("2",app.run_legend.get())
                self.assertEqual(app.key_var.get(),"Double Enter")
                app._commit_smart((.05,.06,.40,.36));root.update()
                self.assertEqual(app.text_value(),"2026/12/31\n2026/1/2\n1/3/2025")
                self.assertEqual(app.selected_text,"12/31\n1/2\n1/3/2025")
                self.assertTrue(app.source_map.lookup(app.text_value(),3))
                app._restore_smart_region()
                self.assertEqual(app.selected_text,"12/31\n1/2\n1/3/2025")
                app.undo_input();root.update()
                self.assertEqual(app.text_value(),"12/31\n1/2\n1/3/2025")
                app.undo_input();root.update()
                self.assertEqual(app.text_value(),"2026/12/31\n2026/1/2")
                # Actual free-rectangle selection follows the same rule.
                app.selection_mode_var.set("Free rectangle");app._selection_mode_changed()
                app.set_zoom(100);app.canvas.xview_moveto(0);app.canvas.yview_moveto(0);root.update()
                app.select_begin(SimpleNamespace(x=app.margin+15,y=app.margin+24,state=0))
                app.select_end(SimpleNamespace(x=app.margin+120,y=app.margin+143,state=0))
                root.update()
                self.assertEqual(app.text_value(),"2026/12/31\n2026/1/2\n1/3/2025")
                self.assertEqual(app.selected_text,"12/31\n1/2\n1/3/2025")
                self.assertIsNotNone(app.source_map.lookup(app.text_value(),2))
                # Explicit whole paste is transformed, never ordinary keystrokes.
                app.replace_text("");root.clipboard_clear();root.clipboard_append("12/31\n1/2")
                app.editor.event_generate("<<Paste>>");root.update()
                self.assertEqual(app.text_value(),"2026/12/31\n2026/1/2")
                app.undo_input();root.update();self.assertEqual(app.text_value(),"12/31\n1/2")
                app.undo_input();root.update();self.assertEqual(app.text_value(),"")
                app.replace_text("other")
                app.select_all();root.clipboard_clear();root.clipboard_append("1/2")
                app.editor.event_generate("<<Paste>>");root.update()
                self.assertEqual(app.text_value(),"2026/1/2")
                app.replace_text("ab");app.editor.mark_set("insert","1.1")
                root.clipboard_clear();root.clipboard_append("1/2")
                app.editor.event_generate("<<Paste>>");root.update()
                self.assertEqual(app.text_value(),"a1/2b")
                app.replace_text("");app.editor.insert("1.0","1/2");root.update()
                self.assertEqual(app.text_value(),"1/2")
                app.replace_text("");root.clipboard_clear();root.clipboard_append("12/31\n$10")
                app.editor.event_generate("<<Paste>>");root.update()
                self.assertEqual(app.text_value(),"12/31\n$10")
                app.auto_year_check.invoke();root.update()
                app.replace_text("");root.clipboard_clear();root.clipboard_append("12/31")
                app.editor.event_generate("<<Paste>>");root.update()
                self.assertEqual(app.text_value(),"12/31")
                app.close();app=None
                saved=Preferences(prefs.path)
                self.assertEqual(saved.settings["date_year"],"2026")
                self.assertEqual(saved.settings["date_year_position"],"before")
                self.assertFalse(saved.settings["auto_year"])
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass
