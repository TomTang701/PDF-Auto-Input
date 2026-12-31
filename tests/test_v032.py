"""Regression checks for the small numeric-sequence addition."""
import unittest
from tkinter import ttk
import tkinter as tk
from unittest.mock import patch
import workbench
from app import Application, create_root
from tests import fresh_app


class NumberRowsTests(unittest.TestCase):
    def test_positive_integers(self):
        self.assertEqual(workbench.generate_number_rows("1", "3", "4"), "1\n4\n7\n10")

    def test_decimal_precision_is_exact(self):
        self.assertEqual(workbench.generate_number_rows("0.00", "0.1", "4"), "0.00\n0.10\n0.20\n0.30")

    def test_negative_step_and_zero(self):
        self.assertEqual(workbench.generate_number_rows("1.5", "-0.5", "5"), "1.5\n1.0\n0.5\n0.0\n-0.5")
        self.assertEqual(workbench.generate_number_rows("-4", "0", "2"), "-4\n-4")

    def test_large_exact_integer_and_single_row(self):
        self.assertEqual(workbench.generate_number_rows("999999999999999999999999", "1", "2"),
                         "999999999999999999999999\n1000000000000000000000000")
        self.assertEqual(workbench.generate_number_rows("12", "1", "1"), "12")

    def test_validation_and_bound(self):
        for values in (("", "1", "1"), ("NaN", "1", "1"), ("1", "Infinity", "1"),
                       ("1e10000", "1", "1"), ("1,000", "1", "1"), ("1", "abc", "1"),
                       ("1", "1", "0"), ("1", "1", "-1"), ("1", "1", "1.5"),
                       ("1", "1", "10001"), ("1"*31, "1", "1")):
            with self.subTest(values=values), self.assertRaises(ValueError):
                workbench.generate_number_rows(*values)
        rows = workbench.generate_number_rows("1", "1", "10000").splitlines()
        self.assertEqual(len(rows), 10000)
        self.assertEqual(rows[-1], "10000")


class NumberRowsGuiTests(unittest.TestCase):
    def test_generate_replace_undo_validation_cancel_and_language(self):
        try:
            root = create_root()
        except tk.TclError as exc:
            self.skipTest(f"No usable desktop/display: {exc}")
        app = None
        try:
            app = fresh_app(root)
            app.language = "en"
            app._apply_language()
            root.geometry("900x600")
            root.update()
            app.replace_text("KEEP\nME")
            app.start_var.set("2"); app.end_var.set("2")
            app.key_var.set("Tab")
            root.update()
            self.assertTrue(app.number_btn.winfo_ismapped())

            def fill(dialog):
                for name, val in (("initial_value","10.00"),("step_value",".25"),("row_count","3")):
                    entry=dialog.nametowidget(name)
                    entry.delete(0,"end");entry.insert(0,val)

            def operate(action):
                errors=[]
                def driver():
                    try: action(root.nametowidget("number_generator"))
                    except BaseException as exc:
                        errors.append(exc)
                        try: root.nametowidget("number_generator").destroy()
                        except (KeyError,tk.TclError): pass
                root.after(30,driver)
                limit=root.after(4000,lambda: root.nametowidget("number_generator").destroy())
                try:app.number_btn.invoke()
                finally:root.after_cancel(limit)
                if errors:raise errors[0]

            def valid(dialog):
                self.assertTrue(app.modal_busy)
                self.assertAlmostEqual(dialog.winfo_x()+dialog.winfo_width()/2,root.winfo_width()/2,delta=2)
                fill(dialog)
                with patch.object(app.engine,"start") as start:
                    dialog.nametowidget("generate").invoke()
                    start.assert_not_called()

            operate(valid)
            self.assertEqual(app.text_value(),"10.00\n10.25\n10.50")
            self.assertEqual(app.raw_total,3)
            self.assertEqual((app.start_var.get(),app.end_var.get()),("1","0"))
            self.assertEqual(app.key_var.get(),"Enter")
            self.assertFalse(app.modal_busy)
            app.undo_input()
            self.assertEqual(app.text_value(),"KEEP\nME")

            def invalid(dialog):
                dialog.nametowidget("row_count").delete(0,"end")
                dialog.nametowidget("row_count").insert(0,"0")
                dialog.nametowidget("generate").invoke()
                self.assertTrue(dialog.winfo_exists())
                self.assertTrue(dialog.nametowidget("error_message").cget("text"))
                self.assertEqual(app.text_value(),"KEEP\nME")
                dialog.nametowidget("cancel").invoke()

            operate(invalid)
            self.assertEqual(app.text_value(),"KEEP\nME")
            app.language="zh";app._apply_language()
            self.assertEqual(app.number_btn.cget("text"),"生成数字…")
            def cancel_zh(dialog):
                self.assertEqual(dialog.nametowidget("generate").cget("text"),"生成并替换")
                dialog.nametowidget("cancel").invoke()
            operate(cancel_zh)
            self.assertFalse(app.modal_busy)
            self.assertEqual(app.text_value(),"KEEP\nME")
        finally:
            if app: app.close()
            else: root.destroy()


if __name__ == "__main__":
    unittest.main()
