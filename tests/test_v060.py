import unittest
from pathlib import Path
from pdf_extract import PDFDocument
from workbench import BatchSession, review_context
from input_engine import Controller, Config
from tests.make_sample import AMOUNTS

SAMPLE=Path(__file__).resolve().parents[1]/"samples/synthetic_statement.pdf"
RECT=(420/612,50/792,560/612,650/792)

class Version060(unittest.TestCase):
    def test_source_rows_match_exact_output(self):
        doc=PDFDocument(SAMPLE)
        try:
            page=doc.page(0)
            for smart in (False,True):
                text,locations=page.extract_with_locations(RECT,smart)
                self.assertEqual(text.splitlines(),AMOUNTS)
                if smart:self.assertEqual(page.smart_boxes(RECT),page.smart_extract(RECT)[1])
                self.assertEqual(len(locations),len(AMOUNTS))
                self.assertTrue(all(0<=l and 0<=t<b<=1 and l<r<=1 for l,t,r,b in locations))
                self.assertEqual(list(locations),sorted(locations,key=lambda box:box[1]))
        finally:doc.close()
    def test_batch_locations(self):
        session=BatchSession(SAMPLE,RECT,(612,792))
        try:
            page=session.read_page(0)
            self.assertEqual(len(page.locations),len(AMOUNTS))
            self.assertEqual(session.read_page(1).locations,())
        finally:session.close()
    def test_review_type(self):
        kind,rows,_,_=review_context("01/01/2026\ninvalid\n02/30/2026",kind="Dates")
        self.assertEqual(kind,"Dates")
        self.assertIn("Invalid date",rows[1].note)
        self.assertIn("Invalid date",rows[2].note)
    def test_provenance_capture_and_invalidation(self):
        from source_tracking import SourceMap, SourceLocation
        m=SourceMap()
        a=SourceLocation(0,(.1,.2,.3,.4))
        b=SourceLocation(1,(.1,.2,.3,.4))
        m.replace("10",(a,))
        m.capture("10","20",(b,),True)
        self.assertEqual(m.lookup("10\n20",2),b)
        self.assertEqual(m.lookup("10\n20",1),a)
        self.assertIsNone(m.lookup("20\n10",1))
        m.adjust("10\n20","10\n","20","30","", (b,))
        self.assertEqual(m.lookup("10\n30",1),a)
        self.assertEqual(m.lookup("10\n30",2),b)
        m.invalidate()
        self.assertIsNone(m.lookup("10\n30",1))
    def test_run_marks(self):
        class Keyboard:
            def foreground(self):return 1
            def is_target(self,h):return h==1
            def send_char(self,c):pass
            def send_key(self,k):pass
        e=Controller(Keyboard())
        e.start("x\n\ny",Config(ignore_blank=True,countdown=0,char_ms=0,line_ms=0),0,target=1)
        self.assertEqual(e.row_marks(),((),1,None))
        e.tick(0);e.tick(0);e.stop()
        self.assertEqual(e.row_marks(),((),None,1))
        e.start("x\n\ny",Config(ignore_blank=True,countdown=0,char_ms=0,line_ms=0),0,target=1)
        for i in range(3):e.tick(0)
        self.assertEqual(e.row_marks(),((1,),3,None))

    def test_marks_uncertain_after_failed_action(self):
        class Keyboard:
            def foreground(self):return 1
            def is_target(self,h):return True
            def send_char(self,c):pass
            def send_key(self,k):raise OSError("Synthetic injection failure")
        e=Controller(Keyboard())
        e.start("x",Config(countdown=0,char_ms=0,line_ms=0,key="Double Enter"),0,target=1)
        e.tick(0);e.tick(0);e.tick(0)
        self.assertEqual(e.state,"Stopped")
        self.assertEqual(e.row_marks(),((),None,1))
    def test_source_map_preserves_blank_and_duplicate_positions(self):
        from source_tracking import SourceMap,SourceLocation
        m=SourceMap();a=SourceLocation(0,(.1,.2,.3,.4));b=SourceLocation(1,(.1,.2,.3,.4))
        m.capture("10\n","10",(b,),True)
        self.assertEqual(m.links("10\n\n10"),(None,None,b))
        m.replace("10\n10",(a,b))
        self.assertEqual(m.lookup("10\n10",2),b)
        m.adjust("10\n10","","10","11","\n10",(a,))
        self.assertEqual(m.links("11\n10"),(a,b))
        m.invalidate()
        self.assertEqual(m.links("11\n10"),(None,None))

class Gui060(unittest.TestCase):
    def test_gutter_location_and_manual_edit_invalidation(self):
        import tkinter as tk
        from app import create_root
        from tests import fresh_app
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            app=fresh_app(root);root.update();app.open_pdf(SAMPLE)
            app.selection_mode_var.set("Two-point smart")
            app._commit_smart(RECT);root.update()
            self.assertTrue(app.locate_source_row(1))
            self.assertTrue(app.canvas.find_withtag("source-location"))
            root.update();self.assertTrue(app.gutter.find_withtag("source-row"))
            self.assertEqual(app.text_value().splitlines(),AMOUNTS)
            app.set_zoom(150);root.update()
            self.assertTrue(app.canvas.find_withtag("source-location"))
            app.editor.insert("1.0","X");root.update()
            self.assertFalse(app.locate_source_row(1))
            self.assertFalse(app.canvas.find_withtag("source-location"))
            root.update();self.assertFalse(app.gutter.find_withtag("source-row"))
        finally:
            if app:app.close()
            else:root.destroy()
    def test_append_next_page_does_not_append_blank(self):
        import tkinter as tk
        from app import create_root
        from tests import fresh_app
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            app=fresh_app(root);root.update();app.open_pdf(SAMPLE)
            app.selection_mode_var.set("Two-point smart")
            app._commit_smart(RECT);root.update()
            existing=app.text_value()
            self.assertFalse(app.append_next_page())
            self.assertEqual(app.text_value(),existing)
            self.assertEqual(app.index,0)
        finally:
            if app:app.close()
            else:root.destroy()

    def test_next_page_success_and_cross_page_source(self):
        import tkinter as tk
        from app import create_root
        from tests import fresh_app
        from reportlab.pdfgen.canvas import Canvas
        from tempfile import TemporaryDirectory
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            with TemporaryDirectory() as temp:
                sample=Path(temp)/"two.pdf"
                c=Canvas(str(sample),pagesize=(612,792))
                for amount in ("10","20"):
                    c.setFont("Helvetica",11);c.drawString(500,730,amount);c.showPage()
                c.save()
                app=fresh_app(root);root.update();app.open_pdf(sample)
                app.selection_mode_var.set("Two-point smart")
                app._commit_smart(RECT);root.update()
                self.assertEqual(app.text_value(),"10")
                self.assertTrue(app.append_next_page())
                root.update();self.assertEqual(app.text_value(),"10\n20")
                self.assertEqual(app.index,1)
                self.assertTrue(app.locate_source_row(1));self.assertEqual(app.index,0)
                self.assertTrue(app.locate_source_row(2));self.assertEqual(app.index,1)
                self.assertFalse(app.append_next_page())
                self.assertEqual(app.text_value(),"10\n20")
                app.close();app=None
        finally:
            if app:app.close()
