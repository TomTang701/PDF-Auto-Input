"""Real PDF geometry and performance regressions for 0.9.3."""
import tempfile
import unittest
from pathlib import Path
from reportlab.pdfgen import canvas
from pdf_extract import PDFDocument
from workbench import BatchSession
from tests.make_sample import AMOUNTS
ROOT=Path(__file__).resolve().parents[1]

class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"edges.pdf"
        c=canvas.Canvas(str(self.path),pagesize=(300,300));c.setFont("Helvetica",12)
        c.drawString(30,250,"ABCD");c.drawString(150,250,"$1,234.56")
        c.drawString(30,200,"SECOND");c.save()
        self.doc=PDFDocument(self.path);self.addCleanup(self.doc.close);self.view=self.doc.page(0)
    def test_edge_advisory_preserves_text_and_ignores_clean_boxes(self):
        v=self.view
        clean=(25/300,35/300,75/300,55/300)
        self.assertEqual(v.extract(clean),"ABCD");self.assertEqual(v.edge_warning_count(clean),0)
        a=next(g for g in v.glyphs if g.text=="A")
        # Exclude the center of A but retain a meaningful fraction of its ink.
        cut=((a.x0+.65*(a.x1-a.x0))/300,35/300,75/300,55/300)
        self.assertEqual(v.extract(cut),"BCD")
        self.assertGreater(v.edge_warning_count(cut),0)
        self.assertEqual(v.extract(cut),"BCD")
        outside=(76/300,35/300,100/300,55/300)
        self.assertEqual(v.edge_warning_count(outside),0)
        self.assertEqual(v.edge_warning_count((a.x1/300,35/300,75/300,55/300)),0)
    def test_smart_snaps_complete_tokens_without_false_warning(self):
        v=self.view;token=v.smart_boxes((25/300,35/300,75/300,55/300))[0]
        l,t,r,b=token
        majority=(l+(r-l)*.25,t,r,b)
        self.assertEqual(v.smart_extract(majority)[0],"ABCD")
        self.assertEqual(v.edge_warning_count(majority,True),0)
        minority=(l,t,l+(r-l)*.3,b)
        self.assertEqual(v.smart_extract(minority)[0],"")
        self.assertGreater(v.edge_warning_count(minority,True),0)
    def test_batch_marks_clipped_text_without_modifying_or_rejecting_it(self):
        v=self.view;a=next(g for g in v.glyphs if g.text=="A")
        rect=((a.x0+.65*(a.x1-a.x0))/300,35/300,75/300,55/300)
        s=BatchSession(self.path,rect,(300,300))
        try:
            page=s.read_page(0)
            self.assertEqual(page.text,"BCD")
            self.assertEqual(page.status,"Review selection edge")
        finally:s.close()

class LargePDFTests(unittest.TestCase):
    def test_native_search_skips_geometry_on_nonmatching_page(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"large.pdf";c=canvas.Canvas(str(path),pagesize=(612,792))
            for n in range(12):
                for row in range(50):c.drawString(24,765-row*14,f"Transaction {n:02d} row {row:02d}: $111.11")
                if n==11:c.drawString(30,30,"Unique target")
                c.showPage()
            c.save()
            doc=PDFDocument(path)
            try:
                shown=doc.page(0)
                with patch("pdf_extract.PageView",side_effect=AssertionError("no glyph geometry needed on absent match")):
                    for idx in range(1,11):self.assertEqual(doc.search_page(idx,"Unique target"),())
                self.assertEqual(len(doc.search_page(11,"Unique target")),1)
                self.assertIn("Transaction 00",shown.extract((0,0,1,1)))
            finally:doc.close()
    def test_indexed_dense_labels_match_reference_across_scroll(self):
        from smart_selection import RowLabelIndex,visible_row_labels
        positions=tuple(i/10000 for i in range(10000))
        idx=RowLabelIndex(positions,20327,16)
        for offset in (0,123.4,2000,10000.5,19700):
            reference=visible_row_labels(positions,20327,16,offset,600)
            self.assertEqual(idx.visible(offset,600),reference)

    def test_font_spacing_matrix_and_exact_financial_text(self):
        words="1111 IIII llll $11.11 -11.11 1 1"
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"fonts.pdf";c=canvas.Canvas(str(path),pagesize=(612,792))
            for j,font in enumerate(["Helvetica","Helvetica-Bold","Courier","Times-Roman","Times-Italic"]):
                for i,size in enumerate([6,8,11,16,22]):
                    c.setFont(font,size);c.drawString(30,750-(j*5+i)*28,words)
            c.save();doc=PDFDocument(path)
            try:
                for smart in (False,True):
                    self.assertEqual(doc.page(0).extract_with_locations((0,0,1,1),smart)[0].splitlines(),[words]*25)
            finally:doc.close()


class UIAdvisoryTests(unittest.TestCase):
    def test_edge_warning_localization(self):
        from i18n import translate
        self.assertEqual(translate("zh","Selection: 1 rows • Review selection edge"),
                         "选区：1 行 • 检查选区边缘")
        self.assertEqual(translate("en","Review selection edge"),"Review selection edge")

    def test_queued_hotkeys_cannot_confirm_two_starts_at_once(self):
        from input_engine import choose_hotkey_event
        self.assertEqual(choose_hotkey_event([(8,21),(8,21)]),(8,21))
        self.assertEqual(choose_hotkey_event([(8,21),(10,22),(8,22)]),(10,22))
        self.assertIsNone(choose_hotkey_event([]))


class EdgeGuiTests(unittest.TestCase):
    def test_nonmodal_edge_advisory_and_language_switch(self):
        import tkinter as tk
        from types import SimpleNamespace
        from app import create_root, MARGIN
        from tests import fresh_app
        try:root=create_root()
        except tk.TclError as exc:self.skipTest(str(exc))
        app=None
        try:
            app=fresh_app(root);root.update()
            self.assertTrue(app.open_pdf(ROOT/"samples/synthetic_statement.pdf"))
            app.set_zoom(175);root.update()
            preview=app.preview_image
            app.set_zoom(175);root.update()
            self.assertIs(app.preview_image,preview)
            app._redraw_pdf_gutter();label_index=app.row_label_index
            app.canvas.yview_moveto(.1);root.update();app._redraw_pdf_gutter()
            self.assertIs(app.row_label_index,label_index)
            app.canvas.yview_moveto(0);root.update()
            view=app.view
            glyph=next(g for g in view.glyphs if g.text=="E")
            y=58
            # First row's initial E is cut and omitted, not silently repaired.
            rect=((glyph.x0+.65*(glyph.x1-glyph.x0))/view.width,45/view.height,310/view.width,70/view.height)
            w,h=app.image_size
            def point(x,y):return SimpleNamespace(x=MARGIN+x*w-app.canvas.canvasx(0),y=MARGIN+y*h-app.canvas.canvasy(0))
            a,b=point(*rect[:2]),point(*rect[2:])
            app.select_begin(a);app.select_move(b);app.select_end(b);root.update()
            self.assertEqual(app.text_value(),"xample transaction 01")
            self.assertIn("Review selection edge",app.pdf_status.get())
            self.assertEqual(app.pdf_status_label.cget("style"),"EdgeWarning.TLabel")
            self.assertFalse(app.modal_busy)
            app.language_var.set("简体中文");app._change_language();root.update()
            self.assertIn("检查选区边缘",app.pdf_status.get())
            app.set_zoom(150);root.update()
            self.assertIn("检查选区边缘",app.pdf_status.get())
            self.assertEqual(app.text_value(),"xample transaction 01")
        finally:
            if app:app.close()
            else:root.destroy()
