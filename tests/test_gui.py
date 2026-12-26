"""GUI smoke test requires a desktop/display; skips explicitly on headless Linux."""
import unittest
import tkinter as tk
from pathlib import Path
from app import Application,create_root,MARGIN
from tests.make_sample import AMOUNTS

class GuiTest(unittest.TestCase):
    def test_open_preview_selection_zoom_edit_close(self):
        try: root=create_root()
        except tk.TclError as exc: self.skipTest(f"No usable desktop/display: {exc}")
        app=None
        try:
            app=Application(root)
            root.update()
            self.assertTrue(app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf"))
            root.update()
            # Simulate canvas drag using actual coordinates with offsets and after scroll.
            for scale in (100,150,75):
                app.set_zoom(scale)
                root.update()
                w,h=app.image_size
                app.canvas.xview_moveto(.25)
                app.canvas.yview_moveto(.25)
                root.update()
                from types import SimpleNamespace
                a=SimpleNamespace(x=MARGIN+420/612*w-app.canvas.canvasx(0),y=MARGIN+50/792*h-app.canvas.canvasy(0))
                b=SimpleNamespace(x=MARGIN+560/612*w-app.canvas.canvasx(0),y=MARGIN+650/792*h-app.canvas.canvasy(0))
                app.select_begin(a); app.select_move(b); app.select_end(b)
                self.assertEqual(app.text_value().splitlines(),AMOUNTS)
            app.goto(1)
            self.assertFalse(app.view.has_text)
            app.replace_text("A\n\nB")
            self.assertEqual(app.raw_total,3)
            self.assertEqual(app.text_value(),"A\n\nB")
            app.root.update()
            app._redraw_gutter()
            self.assertGreaterEqual(len(app.gutter.find_all()),3)
            self.assertEqual(app.text_value(),"A\n\nB")
        finally:
            if app: app.close()
            else: root.destroy()
    def test_batch_apply_undo_and_smooth_restart(self):
        from unittest.mock import patch
        from tkinter import ttk
        try: root=create_root()
        except tk.TclError as exc: self.skipTest(f"No usable desktop/display: {exc}")
        app=None
        try:
            app=Application(root);root.update()
            app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf")
            app.replace_text("KEEP")
            app.append_var.set(True)
            app.selection=(420/612,50/792,560/612,650/792)
            def descendants(w):
                for child in w.winfo_children():
                    yield child
                    yield from descendants(child)
            def batch_dialog_action():
                for child in descendants(root):
                    if isinstance(child,ttk.Button) and child.cget("text")=="Apply selected pages" and str(child.cget("state"))=="normal":
                        child.invoke();return
                root.after(30,batch_dialog_action)
            timer=root.after(30,batch_dialog_action)
            # Avoid hanging a CI runner if the modal is not constructed.
            def bailout():
                for child in root.winfo_children():
                    if isinstance(child,tk.Toplevel):child.destroy()
            limit=root.after(5000,bailout)
            try:
                with patch("app.simpledialog.askstring",return_value="1-2"):
                    app.batch_apply()
            finally:
                root.after_cancel(limit)
                try:root.after_cancel(timer)
                except tk.TclError:pass
            self.assertEqual(app.text_value().splitlines(),["KEEP"]+AMOUNTS)
            app.undo_input()
            self.assertEqual(app.text_value(),"KEEP")
            app.key_var.set("Custom");app.sequence_var.set("Enter, Tab")
            app.action_var.set("400");app.pre_var.set("250")
            self.assertEqual(app._config().actions(),("Enter","Tab"))
            self.assertEqual(app._config().action_ms,400)
            for state in ("Completed","Stopped"):
                app.engine.state=state
                with patch("app.messagebox.askyesno") as confirmation, patch.object(app,"_start") as start:
                    app.start_button()
                    confirmation.assert_not_called()
                    start.assert_called_once_with()
            self.assertFalse(hasattr(app,"pause_btn"))
            self.assertFalse(hasattr(app,"resume_btn"))
            # Opening another PDF never silently arms the retained editor text in replace mode.
            app.append_var.set(False)
            app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf")
            self.assertTrue(app.input_needs_review)
            self.assertEqual(app.text_value(),"KEEP")
            with patch.object(app.engine,"start") as engine_start:
                app._start()
                engine_start.assert_not_called()
            app.replace_text("NEW")
            self.assertFalse(app.input_needs_review)
        finally:
            if app:app.close()
            else:root.destroy()
if __name__=="__main__": unittest.main()
