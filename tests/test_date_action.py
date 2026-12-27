"""Regression coverage for the automatic date-column row action suggestion."""
import unittest
from types import SimpleNamespace
import tkinter as tk
from app import Application

class DateActionTests(unittest.TestCase):
    def setUp(self):
        # Tcl variables work without a desktop. Exercise the actual app update path.
        self.root=tk.Tcl()
        self.text=""
        self.asked=[]
        self.answer=True
        self.app=SimpleNamespace(
            text_value=lambda:self.text, key_var=tk.StringVar(self.root,value="Enter"),
            line_var=tk.StringVar(self.root), _schedule_gutter=lambda:None,
            engine=SimpleNamespace(active=False), modal_busy=False, closing=False,
            row_action_manual=False, date_prompted=False, date_accepted=False, date_prompt_after=None,
            preset_var=tk.StringVar(self.root,value="Choose preset…"),
            root=self.root, raw_total=0, auto_date_var=tk.BooleanVar(self.root,value=True), date_confirm_var=tk.BooleanVar(self.root,value=True))
        self.app._suggest_date_action=lambda: Application._suggest_date_action(self.app)
        self.app._cancel_date_prompt=lambda: Application._cancel_date_prompt(self.app)
        self.app._ask_date_action=lambda: (self.asked.append(self.text) or self.answer)
        self.app._reset_row_action=lambda: Application._reset_row_action(self.app)
        self.app._update_lines=lambda: Application._update_lines(self.app)
        self.app._sync_date_checkbox=lambda: None
    def update(self,text):
        self.text=text
        Application._update_lines(self.app)
        self.root.eval("after 550")
        self.root.update()
    def test_dates_yes_selects_double_enter_and_never_reprompts_on_same_batch(self):
        self.update("12/26/2026\n2026-12-27\n\n12/28/26")
        self.assertEqual(self.app.key_var.get(),"Double Enter")
        self.assertEqual(len(self.asked),1)
        self.update("12/26/2026\n2026-12-27\n12/28/26")
        self.assertEqual(len(self.asked),1)
    def test_no_stays_enter_and_never_reprompts_for_edits(self):
        self.answer=False
        self.update("12/26/2026\n12/27/2026")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.update("12/26/2026\n12/28/2026")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertEqual(len(self.asked),1)
    def test_mixed_invalid_amounts_and_empty_never_prompt(self):
        for value in ("","\n ","$1,234.56\n12.34","12/26/2026\n42","2026-02-29","Date\n2026-12-26","2026-13-01","12/31/2026 extra","12/26/2026\nnot a date"):
            with self.subTest(value=value):
                self.update(value)
                self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertEqual(self.asked,[])
    def test_manual_selection_survives_later_edits(self):
        self.update("2026-12-26")
        self.app.key_var.set("Tab")
        Application._manual_row_action(self.app)
        self.update("2026-12-27")
        self.assertEqual(self.app.key_var.get(),"Tab")
        self.assertEqual(len(self.asked),1)
    def test_clear_then_new_batch_can_prompt_again(self):
        self.update("2026-12-26")
        self.update("")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.answer=False
        self.update("2026-12-27")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertEqual(len(self.asked),2)
    def test_calendar_formats(self):
        from workbench import date_only_rows
        for raw in ("2024-02-29","12/26/2026","12/26/26","26/12/2026","2026/12/26","26.12.2026","Dec 26, 2026","26 December 2026","2026年12月26日","12/26"):
            with self.subTest(raw=raw):self.assertTrue(date_only_rows(raw))
        for raw in ("2025-02-29","02/30/2026","00/12/2026","1,234.56","2026/12-26","123456","12/35","12/26/2026 10:00","\n"):
            with self.subTest(raw=raw):self.assertFalse(date_only_rows(raw))
    def test_unchecked_disables_popup_and_keeps_default_single(self):
        self.app.auto_date_var.set(False)
        Application._toggle_date_suggestion(self.app)
        self.update("2026-12-26\n2026-12-27")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertEqual(self.asked,[])
        self.app.key_var.set("Tab")
        Application._manual_row_action(self.app)
        self.update("2026-12-28")
        self.assertEqual(self.app.key_var.get(),"Tab")
    def test_automatic_without_confirmation_switches_to_double_and_back(self):
        self.app.date_confirm_var.set(False)
        self.update("2026-12-26\n2026-12-27")
        self.assertEqual(self.app.key_var.get(),"Double Enter")
        self.assertEqual(self.asked,[])
        self.update("12/26/2026\n1.23")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertEqual(self.asked,[])
    def test_first_checkbox_overrides_second(self):
        self.app.date_confirm_var.set(False)
        self.app.auto_date_var.set(False)
        self.update("2026-12-26")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertEqual(self.asked,[])
    def test_disable_cancels_pending_prompt_and_resets_single(self):
        self.text="2026-12-26"
        Application._update_lines(self.app)
        self.app.auto_date_var.set(False)
        Application._toggle_date_suggestion(self.app)
        self.root.eval("after 550")
        self.root.update()
        self.assertEqual(self.asked,[])
        self.assertEqual(self.app.key_var.get(),"Enter")
    def test_accepted_then_mixed_reverts_single_without_another_popup(self):
        self.update("2026-12-26")
        self.update("2026-12-26\n123.45")
        self.assertEqual(self.app.key_var.get(),"Enter")
        self.assertEqual(len(self.asked),1)
    def test_no_prompt_if_running_or_manual_choice(self):
        self.app.engine.active=True
        self.update("2026-12-26")
        self.assertEqual(self.asked,[])
        self.app.engine.active=False
        self.app.key_var.set("Down")
        Application._manual_row_action(self.app)
        self.update("2026-12-27")
        self.assertEqual(self.asked,[])
        self.assertEqual(self.app.key_var.get(),"Down")

class CenteredDatePromptTests(unittest.TestCase):
    def test_prompt_is_centered_inside_parent_not_separate_window(self):
        from unittest.mock import MagicMock, patch
        root=MagicMock()
        root.winfo_rootx.return_value=-900
        root.winfo_rooty.return_value=50
        root.winfo_width.return_value=1280
        root.winfo_height.return_value=900
        stub=SimpleNamespace(root=root,closing=False,date_prompt_panel=None)
        with patch("app.tk.Toplevel") as toplevel, patch("app.ttk.Frame") as frame, patch("app.ttk.Label"), patch("app.ttk.Button"):
            # Separate child frames from the panel so only the panel can be placed.
            panel=MagicMock();frame.side_effect=[panel,MagicMock(),MagicMock()]
            toplevel.return_value.winfo_reqwidth.return_value=300
            toplevel.return_value.winfo_reqheight.return_value=120
            Application._ask_date_action(stub)
            toplevel.assert_not_called()
            panel.place.assert_called_once_with(relx=.5,rely=.5,anchor="center")
            panel.lift.assert_called_once()
            panel.grab_set.assert_called_once()
            root.wait_window.assert_called_once_with(panel)
            self.assertIsNone(stub.date_prompt_panel)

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
