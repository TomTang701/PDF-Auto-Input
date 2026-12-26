import unittest
import tempfile
from pathlib import Path
from decimal import Decimal
from reportlab.pdfgen import canvas
from input_engine import Controller,Config
from tests.test_input import FakeKeyboard
from workbench import parse_amount,review_rows,Preferences,batch_extract

class GuardAndSequenceTests(unittest.TestCase):
    def setUp(self):
        self.k=FakeKeyboard(); self.c=Controller(self.k)
    def tick(self,start=0,n=100,step=.05):
        for i in range(n):self.c.tick(start+i*step)
    def test_stop_and_completed_require_explicit_restart(self):
        cfg=Config(countdown=0,char_ms=0,line_ms=0,key="None")
        self.c.start("AB",cfg,0,21);self.c.tick(0);self.c.tick(.01);self.c.stop(.02)
        with self.assertRaises(RuntimeError): self.c.start("AB",cfg,.03,21)
        self.assertEqual(self.k.events,[("char","A")])
        self.c.start("AB",cfg,1,21,restart=True);self.tick(1)
        self.assertEqual(self.c.state,"Completed")
        with self.assertRaises(RuntimeError):self.c.start("AB",cfg,7,21)
    def test_pre_wait_and_interkey_delay(self):
        cfg=Config(countdown=0,char_ms=0,line_ms=0,key="Double Enter",pre_ms=300,action_ms=450)
        self.c.start("A",cfg,0,21)
        self.c.tick(0); self.c.tick(.01);self.c.tick(.30)
        self.assertEqual(self.k.events,[])
        self.c.tick(.32);self.c.tick(.33)
        self.assertEqual(self.k.events,[("char","A"),("key","Enter")])
        self.c.tick(.77);self.assertEqual(len(self.k.events),2)
        self.c.tick(.79);self.assertEqual(self.k.events[-1],("key","Enter"))
        self.assertEqual(self.c.state,"Completed")
    def test_custom_sequence_pause_and_final_skip(self):
        cfg=Config(countdown=0,char_ms=0,line_ms=0,key="Custom",row_sequence=("Down","Enter","Tab"),action_ms=100,last_key=False)
        self.c.start("A\nB",cfg,0,21);self.c.tick(0);self.c.tick(.01);self.c.tick(.02)
        self.k.focus=22;self.c.tick(.03);self.k.focus=21;self.c.toggle_pause(1);self.tick(1)
        self.assertEqual(self.k.events,[("char","A"),("key","Down"),("key","Enter"),("key","Tab"),("char","B")])
    def test_window_handle_reused_by_other_process(self):
        self.k.identity=lambda hwnd:(hwnd,100)
        cfg=Config(countdown=0,char_ms=0,line_ms=0,key="None")
        self.c.start("AB",cfg,0,21);self.c.tick(0);self.c.tick(.01)
        self.k.identity=lambda hwnd:(hwnd,999)
        self.c.tick(.02)
        self.assertEqual(self.c.state,"Paused")
        self.assertEqual(self.k.events,[("char","A")])
    def test_exact_subtotal_with_large_values(self):
        _,total,count=review_rows("1000000000000000000000000000000.01\n0.02")
        self.assertEqual(total,Decimal("1000000000000000000000000000000.03"))
        self.assertEqual(count,2)
    def test_sequence_validation(self):
        for seq in [(),("Alt+F4",),("None",),("Enter",)*6]:
            with self.assertRaises(ValueError):Config(key="Custom",row_sequence=seq).validate()
        for key in ["Enter → Tab","Down → Enter"]:Config(key=key).validate()

class ReviewAndBatchTests(unittest.TestCase):
    def test_negative_currency_formats(self):
        for raw in ["$-1,234.56","1,234.56-","$1,234.56-","−$1,234.56","($1,234.56)"]:
            self.assertEqual(parse_amount(raw),Decimal("-1234.56"),raw)
        for raw in ["--1","(-1)","1,234.56 CR","1,2","$-$1","1e3"]:
            self.assertIsNone(parse_amount(raw),raw)
    def test_equal_value_duplicates(self):
        rows,total,count=review_rows("1,000.00\n1000.00\n-20")
        self.assertIn("Same amount",rows[0].note)
        self.assertIn("Same amount",rows[1].note)
        self.assertEqual(total,Decimal("1980"))
    def test_per_page_details_and_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"statement.pdf";c=canvas.Canvas(str(f),pagesize=(300,400))
            for text in ("A","B",""):
                if text:c.drawString(200,300,text)
                c.showPage()
            c.setPageSize((400,300));c.drawString(150,200,"C");c.showPage();c.save()
            result=batch_extract(f,[0,1,2,3],(.5,0,1,.5),(300,400))
            self.assertEqual([p.rows for p in result.details],[1,1,0,0])
            self.assertEqual(result.selected_text({2}),"B")
            self.assertIn("size",result.details[3].status.lower())
    def test_custom_profile_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Preferences(Path(tmp)/"prefs.json")
            p.save_profile("Custom",{"key":"Custom","char_ms":30,"line_ms":200,"pre_ms":300,"action_ms":450,"row_sequence":["Down","Enter"]})
            p.save()
            p=Preferences(p.path)
            self.assertEqual(p.profiles["Custom"]["pre_ms"],300)
            self.assertEqual(p.profiles["Custom"]["row_sequence"],["Down","Enter"])
if __name__=="__main__":unittest.main()
