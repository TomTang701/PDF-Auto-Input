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
    def test_date_column_dialog_choices_and_opt_out(self):
        from tkinter import ttk
        import time
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(f"No usable desktop/display: {exc}")
        app=None
        try:
            app=Application(root);root.update()
            root.focus_force();app.editor.focus_force();root.update()
            self.assertTrue(app.auto_date_var.get())
            self.assertTrue(app.date_confirm_var.get())
            self.assertEqual(str(app.date_confirm_check.cget("state")),"normal")
            self.assertEqual(app.key_var.get(),"Enter")
            def descendants(w):
                for child in w.winfo_children():
                    yield child
                    yield from descendants(child)
            centers=[]
            def check_center():
                panel=app.date_prompt_panel
                if panel is None:return
                root.update_idletasks();panel.update_idletasks()
                centers.append((abs(panel.winfo_rootx()+panel.winfo_width()/2-root.winfo_rootx()-root.winfo_width()/2),abs(panel.winfo_rooty()+panel.winfo_height()/2-root.winfo_rooty()-root.winfo_height()/2)))
            def choose(label,tries=50):
                buttons=[child for child in descendants(root) if isinstance(child,ttk.Button) and child.cget("text")==label]
                if buttons:
                    check_center()
                    if label=="Double Enter":
                        root.geometry("1040x760+90+60")
                        root.update_idletasks()
                        check_center()
                    buttons[0].invoke()
                elif tries:
                    root.after(25,lambda:choose(label,tries-1))
            def pump(duration=.75):
                end=time.monotonic()+duration
                while time.monotonic()<end:
                    root.update()
                    time.sleep(.01)
            # Real PDF selection: the sample contains 24 valid ISO dates.
            app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf")
            root.update()
            from types import SimpleNamespace
            w,h=app.image_size
            a=SimpleNamespace(x=MARGIN+45/612*w-app.canvas.canvasx(0),y=MARGIN+50/792*h-app.canvas.canvasy(0))
            b=SimpleNamespace(x=MARGIN+125/612*w-app.canvas.canvasx(0),y=MARGIN+650/792*h-app.canvas.canvasy(0))
            app.select_begin(a);app.select_move(b);app.select_end(b)
            self.assertEqual(len(app.text_value().splitlines()),24)
            # Bound the modal wait if the expected button is missing.
            def bailout():
                if app.date_prompt_panel is not None:app.date_prompt_panel.destroy()
                for child in root.winfo_children():
                    if isinstance(child,tk.Toplevel):child.destroy()
            deadline=root.after(2500,bailout)
            choice=root.after(425,lambda:choose("Double Enter"))
            try:pump(1)
            finally:
                root.after_cancel(deadline)
                try:root.after_cancel(choice)
                except tk.TclError:pass
            self.assertEqual(app._config().actions(),("Enter","Enter"))
            self.assertFalse(app.modal_busy)
            self.assertIsNone(app.date_prompt_panel)
            self.assertEqual(len(centers),2)
            self.assertTrue(all(dx<=2 and dy<=2 for dx,dy in centers),centers)
            root.focus_force();app.editor.focus_force();root.update()
            app.replace_text("2026-01-01\n2026-01-02")
            deadline=root.after(2500,bailout)
            choice=root.after(425,lambda:choose("Single Enter"))
            try:pump(1)
            finally:
                root.after_cancel(deadline)
                try:root.after_cancel(choice)
                except tk.TclError:pass
            self.assertEqual(app._config().actions(),("Enter",))
            self.assertTrue(app.date_prompted)
            # Real checkbox click: no popup, and existing selection resets to Enter.
            app.auto_date_check.invoke()
            self.assertFalse(app.auto_date_var.get())
            self.assertEqual(str(app.date_confirm_check.cget("state")),"disabled")
            app.replace_text("2026-01-03\n2026-01-04")
            pump()
            self.assertFalse(app.date_prompted)
            self.assertEqual(app._config().actions(),("Enter",))
            self.assertIsNone(app.date_prompt_panel)
            self.assertFalse(any(isinstance(child,tk.Toplevel) for child in root.winfo_children()))
            # Manual dropdown selection remains honored while editing.
            app.row_action_box.set("Tab")
            app.row_action_box.event_generate("<<ComboboxSelected>>")
            root.update()
            app.editor.insert("end","\n2026-01-05")
            pump()
            self.assertEqual(app._config().actions(),("Tab",))
            # Re-enable automatic detection, but turn off confirmation before the debounce.
            app.auto_date_check.invoke()
            self.assertEqual(str(app.date_confirm_check.cget("state")),"normal")
            app.date_confirm_check.invoke()
            self.assertFalse(app.date_confirm_var.get())
            self.assertEqual(app._config().actions(),("Enter","Enter"))
            pump()
            self.assertFalse(app.date_prompted)
            self.assertIsNone(app.date_prompt_panel)
            self.assertFalse(any(isinstance(child,tk.Toplevel) for child in root.winfo_children()))
            app.replace_text("2026-01-06\n123.45")
            self.assertEqual(app._config().actions(),("Enter",))
        finally:
            if app:app.close()
            else:root.destroy()
    def test_v030_sequence_editor_language_range_and_template(self):
        from tkinter import ttk
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from workbench import Preferences
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(f"No usable desktop/display: {exc}")
        app=None
        with TemporaryDirectory() as tmp:
            prefs=Preferences(Path(tmp)/"prefs.json")
            try:
                with patch("app.Preferences",return_value=prefs):
                    app=Application(root)
                root.update();root.focus_force();root.update()
                self.assertEqual(app.language,"en")
                self.assertEqual(app.end_var.get(),"0")
                self.assertEqual(app.count_var.get(),"1")
                self.assertEqual(tuple(app.row_action_box.cget("values")),("Enter","Double Enter","Tab","Down","Custom","None"))
                self.assertFalse(hasattr(app,"preset_box"))
                root.geometry("900x600+30+30");root.update()
                def within(widget,container):
                    return widget.winfo_ismapped() and widget.winfo_rooty()>=container.winfo_rooty()-1 and widget.winfo_rooty()+widget.winfo_height()<=container.winfo_rooty()+container.winfo_height()+1
                self.assertTrue(within(app.start_btn,root))
                self.assertTrue(within(app.stop_btn,root))
                self.assertTrue(within(app.progress,root))
                self.assertLess(app.settings_canvas.yview()[1],1)
                app.settings_canvas.yview_moveto(1);root.update()
                self.assertTrue(within(app.date_confirm_check,app.settings_canvas))
                self.assertTrue(within(app.start_btn,root))
                app.settings_canvas.yview_moveto(0);root.update()
                self.assertTrue(within(app.row_action_box,app.settings_canvas))
                root.geometry("1280x900+30+30");root.update()
                def walk(w):
                    for child in w.winfo_children():
                        yield child;yield from walk(child)
                failures=[]
                def dialog_action(action):
                    windows=[w for w in root.winfo_children() if isinstance(w,tk.Toplevel)]
                    if not windows:
                        failures.append("Dialog missing");return
                    try:action(windows[-1])
                    except Exception as exc:
                        failures.append(str(exc));windows[-1].destroy()
                def run_modal(open_dialog,action):
                    def bailout():
                        for w in root.winfo_children():
                            if isinstance(w,tk.Toplevel):
                                failures.append("Timed out");w.destroy()
                    limit=root.after(4000,bailout)
                    timer=root.after(60,lambda:dialog_action(action))
                    try:open_dialog()
                    finally:
                        root.after_cancel(limit)
                        try:root.after_cancel(timer)
                        except tk.TclError:pass
                    self.assertEqual(failures,[])
                def button(w,label):
                    return next(x for x in walk(w) if isinstance(x,ttk.Button) and x.cget("text")==label)
                def edit(w):
                    target=next(x for x in walk(w) if x.winfo_name()=="key_capture")
                    listing=next(x for x in walk(w) if isinstance(x,tk.Listbox))
                    self.assertEqual(listing.size(),2)
                    button(w,"Add").invoke();target.focus_force();root.update_idletasks()
                    target.event_generate("<KeyPress>",keysym="Tab",state=0)
                    self.assertEqual(listing.size(),3)
                    # A second press without a fresh Add must not append a key.
                    target.event_generate("<KeyPress>",keysym="Down",state=0)
                    self.assertEqual(listing.size(),3)
                    button(w,"Add").invoke();target.focus_force();root.update_idletasks()
                    target.event_generate("<KeyPress>",keysym="F10",state=0)
                    self.assertEqual(listing.size(),3)
                    target.event_generate("<KeyPress>",keysym="Down",state=0)
                    self.assertEqual(listing.size(),4)
                    button(w,"Move up").invoke()
                    button(w,"Remove").invoke()
                    button(w,"Save sequence").invoke()
                app.row_action_box.set("Custom");app.row_action_box.event_generate("<<ComboboxSelected>>")
                self.assertEqual(app.key_var.get(),"Custom")
                run_modal(app.edit_sequence,edit)
                self.assertEqual(app._config().actions(),("Enter","Enter","Tab"))
                self.assertEqual(Preferences(prefs.path).custom_sequence,("Enter","Enter","Tab"))
                app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf")
                app.selection=(420/612,50/792,560/612,650/792)
                app._draw_selection()
                def save_template(w):
                    button(w,"Save selection…").invoke()
                    tree=next(x for x in walk(w) if isinstance(x,ttk.Treeview))
                    self.assertEqual(len(tree.get_children()),1)
                    tree.selection_set(tree.get_children()[0])
                    button(w,"Apply template").invoke()
                with patch("app.simpledialog.askstring",return_value="Synthetic amounts"):
                    run_modal(app.edit_templates,save_template)
                self.assertEqual(app.text_value().splitlines(),AMOUNTS)
                self.assertEqual(app._config().actions(),("Enter","Enter","Tab"))
                self.assertEqual(app.start_var.get(),"1");self.assertEqual(app.end_var.get(),"0")
                prior=app.text_value()
                app.goto(1)
                with self.assertRaises(ValueError):app.apply_template("Synthetic amounts")
                self.assertEqual(app.text_value(),prior)
                app.goto(0)
                app.start_var.set("2");app.end_var.set("3")
                self.assertEqual(app._config().end_line,3)
                self.assertEqual(app._config().start_line,2)
                original=app.text_value()
                app.language_var.set("简体中文");app._change_language()
                self.assertEqual(app.language,"zh")
                self.assertEqual(app.open_btn.cget("text"),"打开 PDF…")
                self.assertEqual(app.row_action_box.get(),"自定义")
                self.assertEqual(app._config().key,"Custom")
                self.assertEqual(app.text_value(),original)
                self.assertEqual(Preferences(prefs.path).language,"zh")
                app.language_var.set("English");app._change_language()
                self.assertEqual(app.open_btn.cget("text"),"Open PDF…")
                self.assertEqual(app.row_action_box.get(),"Custom")
                self.assertEqual(app.text_value(),original)
                app.replace_text("NEW")
                self.assertEqual(app.start_var.get(),"1");self.assertEqual(app.end_var.get(),"0")
            finally:
                if app:app.close()
                else:root.destroy()
if __name__=="__main__": unittest.main()
