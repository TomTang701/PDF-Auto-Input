"""Headless checks for independently controlled date detection and start confirmation."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import tkinter as tk
from app import Application, start_hint_text
from input_engine import StartConfirmation
from win_input import popup_position

class DateActionTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tcl()
        self.text=""
        self.app=SimpleNamespace(
            text_value=lambda:self.text, key_var=tk.StringVar(self.root,value="Enter"),
            line_var=tk.StringVar(self.root), _schedule_gutter=lambda:None,
            engine=SimpleNamespace(active=False), modal_busy=False, closing=False,
            row_action_manual=False, root=self.root, raw_total=0,
            auto_date_var=tk.BooleanVar(self.root,value=True),
            date_confirm_var=tk.BooleanVar(self.root,value=True),
            preferences=SimpleNamespace(settings={"row_action":"Enter"},set_settings=Mock()))
        self.app._reset_row_action=lambda: Application._reset_row_action(self.app)
        self.app._update_lines=lambda: Application._update_lines(self.app)
        self.app._sync_date_checkbox=Mock()
    def update(self,text):
        self.text=text
        Application._update_lines(self.app)
    def test_auto_dates_independent_of_confirmation(self):
        for enabled in (True,False):
            self.app.date_confirm_var.set(enabled)
            self.update("12/26/2026\n2026-12-27")
            self.assertEqual(self.app.key_var.get(),"Double Enter")
            self.update("$123.45")
            self.assertEqual(self.app.key_var.get(),"Enter")
    def test_disabled_auto_keeps_single_even_if_confirmation_enabled(self):
        self.app.auto_date_var.set(False)
        Application._toggle_date_suggestion(self.app)
        self.update("2026-12-26")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertTrue(self.app.date_confirm_var.get())
    def test_manual_actions_preserved(self):
        self.app.key_var.set("Tab")
        Application._manual_row_action(self.app)
        self.update("2026-12-26")
        self.assertEqual(self.app.key_var.get(),"Tab")
    def test_clear_resets_action(self):
        self.update("2026-12-26")
        self.update("")
        self.assertEqual(self.app.key_var.get(),"Enter")
    def test_mixed_invalid_amounts_and_empty(self):
        for value in ("","\n ","$1,234.56\n12.34","12/26/2026\n42","2026-02-29","Date\n2026-12-26","2026-13-01","12/31/2026 extra","12/26/2026\nnot a date"):
            with self.subTest(value=value):
                self.update(value)
                self.assertEqual(self.app.key_var.get(),"Enter")
    def test_calendar_formats(self):
        from workbench import date_only_rows
        for raw in ("2024-02-29","12/26/2026","12/26/26","26/12/2026","2026/12/26","26.12.2026","Dec 26, 2026","26 December 2026","2026年12月26日","12/26"):
            self.assertTrue(date_only_rows(raw),raw)
        for raw in ("2025-02-29","02/30/2026","00/12/2026","1,234.56","2026/12-26","123456","12/35","12/26/2026 10:00","\n"):
            self.assertFalse(date_only_rows(raw),raw)
    def test_popup_position_clamps_to_monitor_including_negative_coords(self):
        self.assertEqual(popup_position((100,100),(300,150),(0,0,1920,1080)),(108,108))
        self.assertEqual(popup_position((1910,1070),(300,150),(0,0,1920,1080)),(1610,920))
        self.assertEqual(popup_position((-10,100),(300,150),(-1920,0,0,1080)),(-310,108))
    def test_start_prompt_for_all_actions_only_with_hotkey(self):
        self.app.date_confirm_var.set(True)
        self.assertTrue(Application._should_confirm_start(self.app,123))
        self.assertFalse(Application._should_confirm_start(self.app,None))
        self.app.key_var.set("Tab")
        self.assertTrue(Application._should_confirm_start(self.app,123))
        self.app.key_var.set("Double Enter")
        self.app.date_confirm_var.set(False)
        self.assertFalse(Application._should_confirm_start(self.app,123))

class StartConfirmationTests(unittest.TestCase):
    def test_hint_uses_dynamic_hotkey_both_languages(self):
        self.assertEqual(start_hint_text("en","F6"),"F6 again to start · Move mouse to cancel")
        self.assertEqual(start_hint_text("zh","F6"),"再按 F6 开始 · 移动鼠标取消")
    def test_two_presses_and_consumption(self):
        gate=StartConfirmation()
        snapshot=("window","focus",(100,100),"Enter","data")
        self.assertFalse(gate.press(snapshot))
        self.assertTrue(gate.press(snapshot))
        self.assertIsNone(gate.pending)
        self.assertFalse(gate.press(snapshot))
    def test_mouse_move_even_if_returning_resets(self):
        gate=StartConfirmation()
        original=("window","focus",(100,100),"Enter","data")
        moved=("window","focus",(101,100),"Enter","data")
        gate.press(original)
        self.assertFalse(gate.valid(moved))
        self.assertFalse(gate.press(original))
        self.assertTrue(gate.press(original))
    def test_data_or_mode_or_focus_change_rearms_instead_of_starting(self):
        for replacement in (("window","other",(100,100),"Enter","data"),("window","focus",(100,100),"Double Enter","data"),("window","focus",(100,100),"Enter","new")):
            gate=StartConfirmation()
            gate.press(("window","focus",(100,100),"Enter","data"))
            self.assertFalse(gate.press(replacement))
            self.assertTrue(gate.press(replacement))
    def test_cancel_removes_stale_start_confirmation_status(self):
        gate=StartConfirmation();gate.press("snapshot")
        engine=SimpleNamespace(active=False,message="Press start hotkey again to confirm")
        stub=SimpleNamespace(start_confirmation=gate,date_prompt_panel=None,engine=engine)
        Application._cancel_date_prompt(stub)
        self.assertIsNone(gate.pending)
        self.assertEqual(engine.message,"Ready")
        engine.message="Stopped; inspect target"
        Application._cancel_date_prompt(stub)
        self.assertEqual(engine.message,"Stopped; inspect target")
    def test_cancel_clears_confirmation(self):
        gate=StartConfirmation();gate.press("snapshot");gate.clear()
        self.assertFalse(gate.press("snapshot"))
        self.assertFalse(gate.valid(None))
        self.assertIsNone(gate.pending)

class GutterLifecycleTests(unittest.TestCase):
    def test_scheduled_gutter_redraw_is_cancelled_on_close(self):
        root=tk.Tcl()
        called=[]
        stub=SimpleNamespace(root=root,gutter_pending=None,closing=False,_redraw_gutter=lambda:called.append(True))
        Application._schedule_gutter(stub)
        self.assertIn(stub.gutter_pending,root.tk.call("after","info"),"retain the actual scheduled callback ID")
        Application._cancel_gutter(stub)
        root.update()
        self.assertEqual(called,[])
        self.assertIsNone(stub.gutter_pending)

if __name__=="__main__": unittest.main()
