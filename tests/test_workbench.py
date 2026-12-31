import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from reportlab.pdfgen import canvas
from workbench import combine_text, parse_page_range, batch_extract, review_rows, validate_hotkeys, Preferences

class WorkbenchTests(unittest.TestCase):
    def test_append_preserves_blank_rows(self):
        self.assertEqual(combine_text("A\n","B",True),"A\n\nB")
        self.assertEqual(combine_text("A","",True),"A")
        self.assertEqual(combine_text("A","B",False),"B")
    def test_range(self):
        self.assertEqual(parse_page_range("1,3-5,3",5),[0,2,3,4])
        for bad in ("0","5-2","6","a","1,,2",""):
            with self.assertRaises(ValueError): parse_page_range(bad,5)
    def test_batch_geometry_skip_blank_and_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"test.pdf"
            c=canvas.Canvas(str(f),pagesize=(300,400))
            for text in ("A","B",""):
                if text:c.drawString(200,300,text)
                c.showPage()
            c.setPageSize((400,300));c.drawString(200,200,"X");c.showPage();c.save()
            result=batch_extract(f,[0,1,2,3],(.5,0,1,.5),(300,400))
            self.assertEqual(result.text,"A\nB")
            self.assertEqual(result.skipped,[3,4])
    def test_review_exact_and_nonamount(self):
        rows,total,count=review_rows("$1,234.56\n(12.05)\n$1,234.56\n1,2\n\nabc")
        self.assertEqual(total,Decimal("2457.07"))
        self.assertEqual(count,3)
        self.assertEqual(len(rows),6)
        self.assertIn("Repeat",rows[0].note); self.assertIn("Non-amount",rows[3].note)
        self.assertEqual(rows[4].note,"Blank")
        self.assertEqual(rows[2].raw,"$1,234.56")
    def test_hotkey_validation(self):
        self.assertEqual(validate_hotkeys(["F6","F8"]),("F6","F8"))
        for bad in [("F8","F8"),("F12","F10"),("A","F10")]:
            with self.assertRaises(ValueError):validate_hotkeys(bad)
    def test_private_preferences_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"prefs.json"
            p=Preferences(path);p.hotkeys=("F4","F6")
            p.save_profile("Mine",{"key":"Double Enter","char_ms":45,"line_ms":700})
            p.save()
            p=Preferences(path)
            self.assertEqual(p.hotkeys,("F4","F6"))
            self.assertEqual(p.profiles["Mine"]["char_ms"],45)
            self.assertNotIn("text",path.read_text())
            path.write_text("{bad json")
            self.assertEqual(Preferences(path).hotkeys,("F8","F10"))

    def test_v040_settings_persist_and_ignore_sensitive_unrecognized_fields(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"prefs.json"
            p=Preferences(path)
            self.assertTrue(p.settings["double_start"])
            self.assertTrue(p.settings["auto_date"])
            p.set_settings({"double_start":False,"auto_date":False,"mode":"Manual","char_ms":55,"line_ms":500,"countdown":3,"row_action":"Tab","zoom":125,"ignore_blank":True,"text":"PRIVATE","pdf_path":"PRIVATE"})
            p.save()
            self.assertNotIn("PRIVATE",path.read_text())
            q=Preferences(path)
            self.assertEqual(q.settings["double_start"],False)
            self.assertEqual(q.settings["auto_date"],False)
            self.assertEqual(q.settings["mode"],"Manual")
            self.assertEqual(q.settings["row_action"],"Tab")
            self.assertEqual(q.settings["countdown"],3)
            self.assertEqual(q.settings["zoom"],125)
            self.assertTrue(q.settings["ignore_blank"])
            q.set_settings({"char_ms":-1,"double_start":"false","countdown":99,"mode":"bad"})
            self.assertEqual(q.settings["char_ms"],55)
            self.assertFalse(q.settings["double_start"])
            self.assertEqual(q.settings["countdown"],3)
            self.assertEqual(q.settings["mode"],"Manual")
            path.write_text(json.dumps({"language":"zh","settings":{"double_start":"bad","char_ms":99999,"auto_date":False}}))
            r=Preferences(path)
            self.assertEqual(r.language,"zh")
            self.assertTrue(r.settings["double_start"])
            self.assertFalse(r.settings["auto_date"])
            self.assertEqual(r.settings["char_ms"],30)
