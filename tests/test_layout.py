import tempfile
import unittest
from pathlib import Path
from ui_layout import flow_rows, sash_position
from workbench import Preferences

class LayoutLogicTests(unittest.TestCase):
    def test_flow_wraps_without_dropping_widgets(self):
        self.assertEqual(flow_rows([120,100,90],250,6),[(0,1),(2,)])
        self.assertEqual(flow_rows([120,100,90],330,6),[(0,1,2)])
        self.assertEqual(flow_rows([120,100],70,6),[(0,),(1,)])
        self.assertEqual(flow_rows([],100,6),[])
    def test_sash_constrains_both_panes(self):
        self.assertEqual(sash_position(1000,0.55,360,400),550)
        self.assertEqual(sash_position(880,0.65,360,400),480)
        self.assertEqual(sash_position(880,0.35,360,400),360)
        self.assertEqual(sash_position(700,0.55,360,400),332)
    def test_layout_preferences_are_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Preferences(Path(tmp)/"prefs.json")
            self.assertEqual(p.settings["split_percent"],55)
            self.assertFalse(p.settings["advanced_open"])
            p.set_settings({"split_percent":45,"advanced_open":True});p.save()
            p=Preferences(p.path)
            self.assertEqual(p.settings["split_percent"],45);self.assertTrue(p.settings["advanced_open"])
            p.set_settings({"split_percent":99,"advanced_open":1})
            self.assertEqual(p.settings["split_percent"],45);self.assertTrue(p.settings["advanced_open"])

    def test_responsive_window_and_advanced_preserves_values(self):
        import tkinter as tk
        from app import Application,create_root
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        def inside(widget,container):
            return (widget.winfo_ismapped() and widget.winfo_rootx()>=container.winfo_rootx()-2
                    and widget.winfo_rooty()>=container.winfo_rooty()-2
                    and widget.winfo_rootx()+widget.winfo_width()<=container.winfo_rootx()+container.winfo_width()+2
                    and widget.winfo_rooty()+widget.winfo_height()<=container.winfo_rooty()+container.winfo_height()+2)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p=Preferences(Path(tmp)/"prefs.json");app=Application(root,p);root.update()
                sample="\n".join(["12.34","-5.00"]*6);app.replace_text(sample)
                for width,height in ((880,600),(1024,700),(1280,900)):
                    for lang in ("English","简体中文"):
                        root.geometry(f"{width}x{height}+20+20");root.update()
                        app.language_var.set(lang);app._change_language();root.update()
                        self.assertEqual(app.loupe_check.cget("text"),"Auto Magnifier (or hold Alt)" if lang=="English" else "自动放大镜（按住 Alt 亦可）")
                        self.assertTrue(inside(app.loupe_check,app.capturebar))
                        self.assertTrue(inside(app.year_btn,root),(width,height,lang,"Add year"))
                        self.assertTrue(inside(app.auto_year_check,root),(width,height,lang,"Auto year"))
                        for widget in (app.row_action_box,app.mode_box,app.start_btn,app.stop_btn,app.progress,app.advanced_btn):
                            self.assertTrue(inside(widget,root),(width,height,lang,str(widget),widget.winfo_geometry()))
                        self.assertTrue(inside(app.row_action_box,app.primary_settings))
                        self.assertTrue(inside(app.start_btn,app.footer))
                        self.assertTrue(inside(app.stop_btn,app.footer))
                        self.assertFalse(app.advanced_frame.winfo_ismapped())
                        self.assertLessEqual(app.settings_options.winfo_width(),app.settings_canvas.winfo_width()+2)
                        self.assertEqual(app.text_value(),sample)
                        app.editor.yview_moveto(0);root.update()
                        required=4 if height==600 else 6
                        self.assertIsNotNone(app.editor.dlineinfo(f"{required}.0"),f"At least {required} input rows should be visible at {width}x{height} {lang}: {app.editor.winfo_geometry()}")
                app.advanced_btn.invoke();root.update()
                self.assertTrue(app.advanced_frame.winfo_ismapped())
                app.action_var.set("450");app.blank_var.set(True);app.advanced_btn.invoke();root.update()
                self.assertFalse(app.advanced_frame.winfo_ismapped())
                self.assertEqual(app._config().action_ms,450);self.assertTrue(app._config().ignore_blank)
                self.assertIn("忽略空行",app.action_summary.get())
                app.key_var.set("Custom");root.update()
                self.assertTrue(inside(app.seq_edit_btn,app.primary_settings))
                app.pane_sizer.percent=45;app.pane_sizer.apply();root.update()
                self.assertAlmostEqual(app.workspace_pane.sashpos(0)/app.workspace_pane.winfo_width(),.45,delta=.03)
                app.advanced_btn.invoke();app.close();app=None
                p=Preferences(p.path)
                self.assertEqual(p.settings["split_percent"],45);self.assertTrue(p.settings["advanced_open"])
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass

    def test_scaled_fonts_keep_fixed_controls_in_window(self):
        import tkinter as tk
        from app import Application,create_root
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            root.tk.call("tk","scaling",1.9)
            with tempfile.TemporaryDirectory() as tmp:
                app=Application(root,Preferences(Path(tmp)/"prefs.json"))
                root.geometry("1024x700+10+10");root.update()
                for lang in ("English","简体中文"):
                    app.language_var.set(lang);app._change_language();root.update()
                    for widget in (app.open_btn,app.row_action_box,app.mode_box,app.start_btn,app.stop_btn,app.advanced_btn):
                        self.assertTrue(widget.winfo_ismapped(),str(widget))
                        self.assertLessEqual(widget.winfo_rootx()+widget.winfo_width(),root.winfo_rootx()+root.winfo_width()+2,str(widget))
                        self.assertLessEqual(widget.winfo_rooty()+widget.winfo_height(),root.winfo_rooty()+root.winfo_height()+2,str(widget))
                    self.assertLessEqual(app.settings_options.winfo_width(),app.settings_canvas.winfo_width()+2)
                app.close();app=None
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass
