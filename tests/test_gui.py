"""GUI smoke test requires a desktop/display; skips explicitly on headless Linux."""
import unittest
import tkinter as tk
from pathlib import Path
from app import Application,create_root,MARGIN
from tests.make_sample import AMOUNTS
from tests import fresh_app

class GuiTest(unittest.TestCase):
    def test_open_preview_selection_zoom_edit_close(self):
        try: root=create_root()
        except tk.TclError as exc: self.skipTest(f"No usable desktop/display: {exc}")
        app=None
        try:
            app=fresh_app(root)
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
    def test_description_selection_matches_pdf_at_175_percent(self):
        from types import SimpleNamespace
        from tests import fresh_app
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            app=fresh_app(root);root.update()
            app.open_pdf(Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf")
            app.set_zoom(175);root.update()
            app.canvas.xview_moveto(.15);app.canvas.yview_moveto(.25);root.update()
            w,h=app.image_size
            def point(x,y):
                return SimpleNamespace(x=MARGIN+w*x/612-app.canvas.canvasx(0),
                                       y=MARGIN+h*y/792-app.canvas.canvasy(0))
            for mode in ("Free rectangle","Two-point smart"):
                app.selection_mode_var.set(mode);root.update()
                for x1,include_date in ((150,False),(42,True)):
                    a,b=point(x1,280),point(300,370)
                    app.select_begin(a)
                    if mode=="Free rectangle":
                        app.select_move(b);app.select_end(b)
                    else:
                        app.select_end(a);app.select_begin(b);app.select_end(b)
                    expected=[(f"2026-01-{i:02d} " if include_date else "")+
                              f"Example transaction {i:02d}" for i in range(10,14)]
                    self.assertEqual(app.text_value().splitlines(),expected)
                    if mode=="Two-point smart":app.close_smart_selection()
        finally:
            if app:app.close()
            else:root.destroy()
    def test_batch_apply_undo_and_smooth_restart(self):
        from unittest.mock import patch
        from tkinter import ttk
        try: root=create_root()
        except tk.TclError as exc: self.skipTest(f"No usable desktop/display: {exc}")
        app=None
        try:
            app=fresh_app(root);root.update()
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
    def test_date_detection_and_confirmation_independent(self):
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(f"No usable desktop/display: {exc}")
        app=None
        try:
            app=fresh_app(root);root.update()
            app.replace_text("2026-01-01\n2026-01-02")
            root.update()
            self.assertEqual(app.key_var.get(),"Double Enter")
            self.assertIsNone(app.date_prompt_panel)
            self.assertTrue(app._should_confirm_start(123))
            app.auto_date_check.invoke()
            self.assertEqual(app.key_var.get(),"Enter")
            self.assertEqual(str(app.date_confirm_check.cget("state")),"normal")
            self.assertTrue(app._should_confirm_start(123))
            app.date_confirm_check.invoke()
            self.assertFalse(app._should_confirm_start(123))
            app.auto_date_check.invoke()
            self.assertEqual(app.key_var.get(),"Double Enter")
            self.assertFalse(app._should_confirm_start(123))
            app.replace_text("123.45")
            self.assertEqual(app.key_var.get(),"Enter")
        finally:
            if app:app.close()
            else:root.destroy()
    def test_v040_settings_survive_close_and_restart_without_document(self):
        from tempfile import TemporaryDirectory
        from workbench import Preferences
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(f"No usable desktop/display: {exc}")
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"prefs.json"
            app=Application(root,Preferences(p))
            app.auto_date_var.set(False);app.date_confirm_var.set(False)
            app.mode_var.set("Manual");app.count_var.set("3");app.char_var.set("80")
            app.delay_var.set("450");app.last_var.set(False);app.blank_var.set(True)
            app.trim_var.set(True);app.append_var.set(True);app.set_zoom(125)
            app.key_var.set("Tab");app._manual_row_action()
            app.replace_text("SYNTHETIC PRIVATE")
            app.start_var.set("2");app.end_var.set("3")
            app.close()
            self.assertNotIn("SYNTHETIC PRIVATE",p.read_text(encoding="utf-8"))
            root=create_root();app=Application(root,Preferences(p))
            try:
                self.assertFalse(app.auto_date_var.get());self.assertFalse(app.date_confirm_var.get())
                self.assertEqual(app.mode_var.get(),"Manual")
                self.assertEqual(app.key_var.get(),"Tab")
                self.assertEqual((app.count_var.get(),app.char_var.get(),app.delay_var.get()),("3","80","450"))
                self.assertFalse(app.last_var.get());self.assertTrue(app.blank_var.get())
                self.assertTrue(app.trim_var.get());self.assertTrue(app.append_var.get())
                self.assertEqual(app.zoom,125)
                self.assertEqual(app.text_value(),"")
                self.assertEqual((app.start_var.get(),app.end_var.get()),("1","0"))
            finally:app.close()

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
                self.assertTrue(within(app.date_confirm_check,app.settings_canvas),f"checkbox={app.date_confirm_check.winfo_geometry()} root_y={app.date_confirm_check.winfo_rooty()}, viewport={app.settings_canvas.winfo_geometry()} root_y={app.settings_canvas.winfo_rooty()}, scroll={app.settings_canvas.yview()}")
                self.assertTrue(within(app.start_btn,root))
                app.settings_canvas.yview_moveto(0);root.update()
                self.assertTrue(within(app.row_action_box,app.primary_settings))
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
