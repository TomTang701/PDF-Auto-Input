import tempfile
import unittest
import tkinter as tk
from pathlib import Path
from PIL import Image
from pdf_extract import PDFDocument
from pdf_tools import lens_visible, lens_position, lens_image
from tests.make_sample import AMOUNTS

ROOT=Path(__file__).resolve().parents[1]
class PDFTools(unittest.TestCase):
    def test_native_search_and_independent_page(self):
        doc=PDFDocument(ROOT/"samples/synthetic_statement.pdf")
        try:
            view=doc.page(0)
            result=view.find_text("eXample transaction",100)
            self.assertEqual(len(result),24)
            self.assertTrue(all(0<=r[0]<r[2]<=1 and 0<=r[1]<r[3]<=1 for rects in result for r in rects))
            amounts=view.find_text("$1,234.56",100)
            self.assertEqual(len(amounts),1)
            self.assertEqual(view.extract(amounts[0][0]),"$1,234.56")
            self.assertEqual(doc.search_page(1,"Example",100),())
            self.assertEqual(view.extract((420/612,50/792,560/612,650/792)).splitlines(),AMOUNTS)
        finally:doc.close()
    def test_multiple_pages_and_visual_order(self):
        from reportlab.pdfgen import canvas
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"multipage.pdf"
            c=canvas.Canvas(str(path),pagesize=(300,400))
            c.drawString(20,100,"Keyword bottom");c.drawString(20,300,"KEYWORD top");c.showPage()
            c.showPage();c.drawString(80,200,"keyword page three");c.save()
            doc=PDFDocument(path)
            try:
                first=doc.search_page(0,"keyword");self.assertEqual(len(first),2)
                self.assertLess(first[0][0][1],first[1][0][1])
                self.assertEqual(doc.search_page(1,"keyword"),())
                self.assertEqual(len(doc.search_page(2,"keyword")),1)
                self.assertEqual(len(doc.search_page(0,"keyword",1)),1)
            finally:doc.close()
    def test_lens_trigger_boundaries(self):
        self.assertTrue(lens_visible(True,True,100,True,False))
        self.assertFalse(lens_visible(True,True,125,True,False))
        self.assertFalse(lens_visible(True,True,75,False,False))
        self.assertFalse(lens_visible(True,False,75,True,False))
        self.assertTrue(lens_visible(True,False,300,False,True))
        self.assertFalse(lens_visible(False,True,75,True,True))
    def test_lens_position_avoids_cursor_and_viewport_edges(self):
        for x,y in ((0,0),(399,299),(200,150),(100,70),(395,0)):
            a,b=lens_position(x,y,400,300,160,110)
            self.assertTrue(0<=a<=240 and 0<=b<=190)
            self.assertFalse(a<=x<=a+160 and b<=y<=b+110)
        self.assertIsNone(lens_position(20,20,90,80,160,110))
    def test_lens_sample_center_and_edge_padding(self):
        source=Image.new("RGB",(100,100),"white")
        source.paste("red",(48,48,53,53))
        img=lens_image(source,(.5,.5),(100,100),(60,60),3)
        self.assertEqual(img.size,(60,60));self.assertEqual(img.getpixel((30,30)),(255,0,0))
        edge=lens_image(source,(0,0),(100,100),(60,60),3)
        self.assertEqual(edge.getpixel((0,0)),(255,255,255))
    def test_gui_search_preserves_capture_and_lens_cleanup(self):
        from app import Application,create_root,MARGIN
        from workbench import Preferences
        from types import SimpleNamespace
        import time
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                app=Application(root,Preferences(Path(tmp)/"settings.json"));root.geometry("1000x700+10+10");root.update()
                self.assertTrue(app.open_pdf(ROOT/"samples/synthetic_statement.pdf"))
                app.set_zoom(50);app.selection_mode_var.set("Two-point smart")
                app._commit_smart((420/612,50/792,560/612,650/792));root.update()
                previous=app.text_value();rect=app.selection
                app.search.toggle();app.search.query.set("Example transaction");app.search.start()
                deadline=time.monotonic()+4
                while app.search.busy and time.monotonic()<deadline:root.update();time.sleep(.01)
                self.assertEqual(len(app.search.results),24)
                self.assertEqual(app.text_value(),previous);self.assertEqual(app.selection,rect)
                self.assertTrue(app.canvas.find_withtag("search-match"))
                app.search.next(1);root.update();self.assertEqual(app.search.current,1)
                app.set_zoom(75);root.update();self.assertTrue(app.canvas.find_withtag("search-match"))
                app.search.hide();root.update();self.assertFalse(app.canvas.find_withtag("search-match"))
                app.selection_mode_var.set("Free rectangle")
                app.set_zoom(50);app.canvas.xview_moveto(0);app.canvas.yview_moveto(0);root.update()
                pos=SimpleNamespace(x=MARGIN+220,y=MARGIN+35,state=0)
                app.select_begin(pos);app.select_move(SimpleNamespace(x=pos.x+25,y=pos.y+25,state=0));root.update()
                app.loupe.render_now();root.update()
                self.assertTrue(app.canvas.find_withtag("loupe"))
                app.select_end(SimpleNamespace(x=pos.x+25,y=pos.y+25,state=0));root.update()
                self.assertFalse(app.canvas.find_withtag("loupe"))
                app.set_zoom(150);app.loupe_var.set(False);app.canvas.xview_moveto(0);app.canvas.yview_moveto(0);root.update()
                from unittest.mock import patch
                with patch("pdf_tools.alt_physically_down",return_value=False):
                    for mask in (0,0x8,0x20000,0x100,0x10):
                        app.loupe.motion(SimpleNamespace(x=MARGIN+100,y=MARGIN+50,state=mask));app.loupe.render_now();root.update()
                        self.assertFalse(app.canvas.find_withtag("loupe"))
                with patch("pdf_tools.alt_physically_down",return_value=True), patch.object(app.loupe,"_pointer",return_value=(MARGIN+100,MARGIN+50)):
                    app.loupe.motion(SimpleNamespace(x=MARGIN+100,y=MARGIN+50,state=0));app.loupe.render_now();root.update()
                    self.assertTrue(app.canvas.find_withtag("loupe"))
                app.loupe.release();root.update()
                self.assertFalse(app.canvas.find_withtag("loupe"))
                app.close();app=None
        finally:
            if app:app.close()
            else:
                try:root.destroy()
                except tk.TclError:pass
