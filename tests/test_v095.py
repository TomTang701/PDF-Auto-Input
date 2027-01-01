"""Regression tests for explicit year completion and high-zoom magnifier."""
import unittest
from pdf_tools import lens_visible

class CompleteDateYears(unittest.TestCase):
    def complete(self,text,year,*args):
        from workbench import complete_date_years
        return complete_date_years(text,year,*args)

    def test_only_unambiguous_us_month_day_rows_are_completed(self):
        text="  12/31 \n1/2\n12/31/2025\n01/03/25\n2025-01-01\n12/31 amount\n12/32\n31/12\n3-4\n3.4\n$12.34\n\n"
        result,count=self.complete(text,"2026")
        self.assertEqual(result,"  12/31/2026 \n1/2/2026\n12/31/2025\n01/03/25\n2025-01-01\n12/31 amount\n12/32\n31/12\n3-4\n3.4\n$12.34\n\n")
        self.assertEqual(count,2)

    def test_year_first_preserves_order_width_and_unrelated_rows(self):
        text="  12/31 \n01/02\n2/29\n31/12\n2024/1/1\n$2.00\n"
        result,count=self.complete(text,"2026","before")
        self.assertEqual(result,"  2026/12/31 \n2026/01/02\n2/29\n31/12\n2024/1/1\n$2.00\n")
        self.assertEqual(count,2)
        from workbench import date_only_rows
        self.assertTrue(date_only_rows(self.complete("12/31\n01/02","2026","before")[0]))
        self.assertEqual(self.complete("12/31","2026","after"),("12/31/2026",1))
        with self.assertRaises(ValueError):self.complete("12/31","2026","unknown")

    def test_leap_day_is_validated_against_custom_year(self):
        self.assertEqual(self.complete("2/29\n2/28","2027"),("2/29\n2/28/2027",1))
        self.assertEqual(self.complete("2/29","2028"),("2/29/2028",1))

    def test_invalid_year_is_rejected(self):
        for year in ("", "27", "0000", "10000", "+2027", "２０２７", "202a"):
            with self.subTest(year=year),self.assertRaises(ValueError):
                self.complete("12/31",year)

    def test_non_date_rows_and_line_endings_unchanged(self):
        text="1/1\r\ntext\r\n\r\n12/31\r"
        self.assertEqual(self.complete(text,"2027"),("1/1/2027\r\ntext\r\n\r\n12/31/2027\r",2))
        self.assertEqual(self.complete("05/06/2025\n\n", "2027"),("05/06/2025\n\n",0))

    def test_date_only_detection_still_accepts_completed_rows(self):
        from workbench import date_only_rows
        value,count=self.complete("12/31\n1/1\n", "2026")
        self.assertEqual(count,2)
        self.assertTrue(date_only_rows(value))

class MagnifierAtAnyZoom(unittest.TestCase):
    def test_automatic_all_supported_zoom_levels(self):
        for zoom in (50,75,100,125,150,175,200,250,300):
            with self.subTest(zoom=zoom):
                self.assertTrue(lens_visible(True,True,zoom,True,False))
                self.assertFalse(lens_visible(True,False,zoom,True,False))
                self.assertFalse(lens_visible(True,True,zoom,False,False))
                self.assertTrue(lens_visible(True,False,zoom,False,True))
                self.assertFalse(lens_visible(False,True,zoom,True,True))


class DateYearEditorEntry(unittest.TestCase):
    def test_editor_command_is_available(self):
        from app import Application
        self.assertTrue(callable(getattr(Application,"complete_years",None)))

    def test_dialog_validation_count_application_cancel_and_undo(self):
        import tkinter as tk
        from datetime import date
        from app import create_root
        from tests import fresh_app
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            app=fresh_app(root);root.geometry("880x600+10+10");root.update()
            original="12/31\n1/1\n"
            app.replace_text(original);app.start_var.set("2");app.end_var.set("2")
            self.assertTrue(app.year_btn.winfo_ismapped())
            self.assertEqual(app.key_var.get(),"Double Enter")
            def operate(action):
                errors=[]
                def driver():
                    panel=None
                    try:
                        panel=root.nametowidget("date_year")
                        action(panel)
                    except BaseException as exc:
                        errors.append(exc)
                        if panel is not None:panel.destroy()
                root.after(30,driver)
                timer=root.after(4000,lambda:root.nametowidget("date_year").destroy())
                try:app.year_btn.invoke()
                finally:root.after_cancel(timer)
                if errors:raise errors[0]
            def apply(panel):
                self.assertTrue(app.modal_busy)
                e=panel.nametowidget("year")
                self.assertEqual(e.get(),str(date.today().year))
                e.delete(0,"end");e.insert(0,"27")
                root.update_idletasks()
                self.assertEqual(str(panel.nametowidget("apply").cget("state")),"disabled")
                e.delete(0,"end");e.insert(0,"2026")
                root.update_idletasks()
                self.assertEqual(str(panel.nametowidget("apply").cget("state")),"normal")
                self.assertIn("2",panel.nametowidget("summary").cget("text"))
                self.assertIn("12/31/2026",panel.nametowidget("summary").cget("text"))
                panel.nametowidget("apply").invoke()
            operate(apply)
            self.assertEqual(app.text_value(),"12/31/2026\n1/1/2026\n")
            self.assertEqual(app.key_var.get(),"Double Enter")
            self.assertEqual(app.start_var.get(),"2")
            self.assertEqual(app.end_var.get(),"2")
            app.undo_input();root.update()
            self.assertEqual(app.text_value(),original)
            app.language="zh";app._apply_language();root.update()
            self.assertEqual(app.year_btn.cget("text"),"补全年份…")
            def prefix(panel):
                e=panel.nametowidget("year")
                e.delete(0,"end");e.insert(0,"2026")
                position=panel.nametowidget("position");position.current(1)
                position.event_generate("<<ComboboxSelected>>")
                root.update_idletasks()
                self.assertIn("2026/12/31",panel.nametowidget("summary").cget("text"))
                self.assertIn("2",panel.nametowidget("summary").cget("text"))
                panel.nametowidget("apply").invoke()
            operate(prefix)
            self.assertEqual(app.text_value(),"2026/12/31\n2026/1/1\n")
            self.assertEqual(app.key_var.get(),"Double Enter")
            self.assertEqual(app.start_var.get(),"2")
            self.assertEqual(app.end_var.get(),"2")
            app.undo_input();root.update()
            self.assertEqual(app.text_value(),original)
            def cancel(panel):
                self.assertEqual(panel.nametowidget("apply").cget("text"),"补全")
                panel.nametowidget("cancel").invoke()
            operate(cancel)
            self.assertEqual(app.text_value(),original)
            self.assertFalse(app.modal_busy)
        finally:
            if app:app.close()
            else:root.destroy()
