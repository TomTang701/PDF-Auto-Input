import json
import tempfile
import unittest
from pathlib import Path
from input_engine import Config,validate_sequence
from win_input import key_plan
from workbench import Preferences,review_rows

class KeyAndReviewTests(unittest.TestCase):
    def test_default_countdown_and_visible_actions(self):
        import input_engine
        self.assertEqual(Config().countdown,1)
        self.assertEqual(input_engine.DISPLAY_KEYS,("Enter","Double Enter","Tab","Down","Custom","None"))
    def test_single_capture_maps_physical_keys(self):
        from key_actions import capture_key
        for sym,expected in (("Return","Enter"),("Tab","Tab"),("Down","Down"),("F9","F9"),("KP_2","NumPad 2"),("KP_Down","NumPad Down"),("BackSpace","Backspace"),("a","A"),("7","7"),("comma","Comma"),("KP_Enter","NumPad Enter")):
            with self.subTest(sym=sym):self.assertEqual(capture_key(sym,0,("F8","F10")),expected)
        for sym,state in (("F8",0),("F10",0),("Control_L",0),("a",4),("Alt_L",0),("Super_L",0)):
            with self.subTest(sym=sym),self.assertRaises(ValueError):
                capture_key(sym,state,("F8","F10"))
    def test_one_capture_per_add_and_cancel(self):
        from key_actions import SingleKeyCapture
        capture=SingleKeyCapture(["Enter"],("F8","F10"))
        self.assertIsNone(capture.accept("Tab",0))
        capture.begin()
        self.assertEqual(capture.accept("Tab",0),"Tab")
        self.assertIsNone(capture.accept("Down",0))
        self.assertEqual(capture.sequence,["Enter","Tab"])
        capture.begin()
        with self.assertRaises(ValueError):capture.accept("F10",0)
        self.assertTrue(capture.armed)
        capture.cancel()
        self.assertIsNone(capture.accept("Down",0))
        capture.begin();capture.accept("Down",0)
        self.assertEqual(capture.sequence,["Enter","Tab","Down"])
    def test_expanded_sequences_and_scan_codes(self):
        self.assertEqual(validate_sequence(("Enter","A","Backspace","F9","NumPad Enter")),("Enter","A","Backspace","F9","NumPad Enter"))
        self.assertEqual(key_plan("A",False),(0x1e,False))
        self.assertEqual(key_plan("Backspace",False),(0x0e,False))
        self.assertEqual(key_plan("F9",False),(0x43,False))
        self.assertEqual(key_plan("Left",False),(0x4b,True))
        self.assertEqual(key_plan("NumPad Enter",False),(0x1c,True))
        self.assertEqual(key_plan("NumPad 7",True),(0x47,False))
        with self.assertRaises(ValueError):key_plan("NumPad 7",False)
    def test_preferences_reject_active_control_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Preferences(Path(tmp)/"prefs.json")
            with self.assertRaises(ValueError):p.set_custom_sequence(("Enter","F10"),200)
            p.set_custom_sequence(("Enter","F9"),200)
            p.save()
            self.assertEqual(Preferences(p.path).custom_sequence,("Enter","F9"))
    def test_contextual_review_does_not_flag_plain_description(self):
        from workbench import review_context
        kind,rows,total,count=review_context("Office supplies\nShipping\nOffice supplies")
        self.assertEqual(kind,"Text")
        self.assertEqual(rows[1].note,"")
        self.assertIn("Repeat",rows[0].note)
        self.assertEqual(total,0)
        self.assertEqual(count,0)
    def test_contextual_date_and_amount_checks(self):
        from workbench import review_context
        kind,rows,total,count=review_context("2026-12-01\n2026-12-02\n2026-12-03\n2026-02-31")
        self.assertEqual(kind,"Dates");self.assertIn("Invalid date",rows[-1].note)
        self.assertEqual(count,0)
        kind,rows,total,count=review_context("1.20\n2.30\n3.00\ninvalid")
        self.assertEqual(kind,"Amounts");self.assertIn("Non-amount",rows[-1].note)
        self.assertEqual(str(total),"6.50")
        self.assertEqual(count,3)

if __name__=="__main__":unittest.main()
