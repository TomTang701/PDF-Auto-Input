import unittest
from pathlib import Path
from pdf_extract import PDFDocument
from tests.make_sample import AMOUNTS
from workbench import Preferences

ROOT=Path(__file__).resolve().parents[1]

class SmartPDFTest(unittest.TestCase):
    def setUp(self):
        self.doc=PDFDocument(ROOT/'samples/synthetic_statement.pdf')
    def tearDown(self): self.doc.close()
    def test_token_majority_and_complete_amounts(self):
        view=self.doc.page(0)
        rect=(420/612,50/792,560/612,650/792)
        text,boxes=view.smart_extract(rect)
        self.assertEqual(text.splitlines(),AMOUNTS)
        self.assertTrue(boxes)
        # Clip the first amount's leftmost character while retaining most of the token.
        first=boxes[0]
        narrow=(first[0]+(first[2]-first[0])*.15,first[1],first[2],first[3])
        self.assertEqual(view.smart_extract(narrow)[0],AMOUNTS[0])
        self.assertEqual(view.smart_extract((first[0],first[1],first[0]+(first[2]-first[0])*.15,first[3]))[0], '')
    def test_blank_page(self):
        self.assertEqual(self.doc.page(1).smart_extract((0,0,1,1)),('',()))
    def test_nearby_column_and_rotated_crop(self):
        from tempfile import TemporaryDirectory
        from reportlab.pdfgen import canvas
        import pypdfium2 as pdfium
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/'rotated.pdf';c=canvas.Canvas(str(f),pagesize=(300,400))
            c.setPageRotation(90);c.saveState();c.translate(400,0);c.rotate(90)
            c.drawString(40,230,'-1,234.56');c.drawString(120,230,'12.34')
            c.drawString(40,200,'($25.00)');c.drawString(120,200,'89.00')
            c.restoreState();c.save()
            d=PDFDocument(f)
            try:
                p=d.page(0)
                result=p.smart_extract((39/p.width,0,124/p.width,1))[0]
                self.assertEqual(result,'-1,234.56\n($25.00)')
            finally:d.close()
    def test_preserve_original_explicit_spaces(self):
        from tempfile import TemporaryDirectory
        from reportlab.pdfgen import canvas
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/'spaces.pdf';c=canvas.Canvas(str(f),pagesize=(200,200))
            c.setFont('Times-Roman',12);c.drawString(30,100,'A I');c.drawString(30,80,'W W');c.save()
            d=PDFDocument(f)
            try:
                p=d.page(0)
                self.assertEqual(p.extract((0,0,1,1)),'A I\nW W')
                self.assertEqual(p.smart_extract((0,0,1,1))[0],'A I\nW W')
            finally:d.close()
    def test_batch_smart_preserves_whole_token(self):
        from workbench import BatchSession
        p=self.doc.page(0);boxes=p.smart_extract((420/612,50/792,560/612,650/792))[1]
        l,t,r,b=boxes[0];rect=(l+(r-l)*.16,t,r,b)
        session=BatchSession(ROOT/'samples/synthetic_statement.pdf',rect,(p.width,p.height),smart=True)
        try:self.assertEqual(session.read_page(0).text,AMOUNTS[0])
        finally:session.close()

class EditGeometryTest(unittest.TestCase):
    def test_movement_clamps_and_preserves_size(self):
        from smart_selection import edit_rect
        r=edit_rect((.2,.2,.5,.5),'move',(.4,.4),(.99,.99))
        for x,y in zip(r,(.7,.7,1.,1.)): self.assertAlmostEqual(x,y)
    def test_resize_crosses_and_clamps(self):
        from smart_selection import edit_rect
        self.assertEqual(edit_rect((.2,.2,.5,.5),'nw',(.2,.2),(.7,-.2)),(.5,0.,.7,.5))
    def test_adjust_append_does_not_duplicate(self):
        from smart_selection import Capture
        c=Capture.create('KEEP','1\n2',True)
        self.assertEqual(c.adjust('KEEP\n1\n2','2\n3').result,'KEEP\n2\n3')
        self.assertEqual(c.adjust('KEEP\n1\n2\nOTHER','2\n3').result,'KEEP\n2\n3\nOTHER')
        self.assertIsNone(c.adjust('KEEP\nEDIT\n2','3'))
    def test_preference_validation(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            p=Preferences(Path(tmp)/'prefs.json')
            self.assertEqual(p.settings['selection_mode'],'Free rectangle')
            p.set_settings({'selection_mode':'Two-point smart'});p.save()
            p=Preferences(p.path)
            self.assertEqual(p.settings['selection_mode'],'Two-point smart')
            p.set_settings({'selection_mode':'invalid'})
            self.assertEqual(p.settings['selection_mode'],'Two-point smart')

class SmartGuiTest(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from app import create_root
        from tests import fresh_app
        try:self.root=create_root()
        except tk.TclError as exc:self.skipTest(f'No usable desktop/display: {exc}')
        self.app=fresh_app(self.root);self.root.update()
        self.addCleanup(self.app.close)
        self.app.open_pdf(ROOT/'samples/synthetic_statement.pdf');self.root.update()
    def point(self,x,y):
        from app import MARGIN
        from types import SimpleNamespace
        a=self.app;w,h=a.image_size
        return SimpleNamespace(x=MARGIN+w*x-a.canvas.canvasx(0),y=MARGIN+h*y-a.canvas.canvasy(0))
    def select_amounts(self):
        a=self.app;a.selection_mode_var.set('Two-point smart')
        p=self.point(420/612,50/792);q=self.point(560/612,650/792)
        a.select_begin(p);a.select_end(p);a.smart_motion(q)
        # Flush the throttled canvas preview before inspecting its items.
        self.root.after(35);self.root.update()
        self.assertTrue(a.canvas.find_withtag('smart-highlight'))
        a.select_begin(q);a.select_end(q)
        self.assertEqual(a.selected_text.splitlines(),AMOUNTS)
        self.root.update();a._redraw_pdf_gutter()
        highlighted=a.pdf_gutter.find_withtag("pdf-row-highlight")
        self.assertTrue(highlighted)
    def test_two_point_edit_close_and_undo(self):
        a=self.app;a.replace_text('KEEP');a.append_var.set(True)
        self.select_amounts();self.assertEqual(a.text_value().splitlines(),['KEEP']+AMOUNTS)
        l,t,r,b=a.selection
        start=self.point((l+r)/2,b);end=self.point((l+r)/2,100/792)
        a.select_begin(start);a.select_move(end);a.select_end(end)
        self.assertEqual(a.text_value().splitlines(),['KEEP']+AMOUNTS[:2])
        self.assertEqual(len(a.canvas.find_withtag('smart-handle')),8)
        a.undo_input();self.assertEqual(a.text_value().splitlines(),['KEEP']+AMOUNTS)
        a.close_smart_selection();self.assertIsNone(a.selection)
        self.assertEqual(a.text_value().splitlines(),['KEEP']+AMOUNTS)
    def test_zoom_page_return_and_cancel(self):
        a=self.app;a.selection_mode_var.set('Two-point smart')
        p=self.point(420/612,50/792);a.select_begin(p);a.select_end(p)
        a.set_zoom(150);self.root.update();a.canvas.yview_moveto(.2);self.root.update()
        q=self.point(560/612,650/792);a.select_begin(q);a.select_end(q)
        self.assertEqual(a.text_value().splitlines(),AMOUNTS)
        old=a.selection;a.goto(1);self.assertIsNone(a.selection)
        a.goto(0);self.assertEqual(a.selection,old)
        a.close_smart_selection();a.select_begin(self.point(.1,.1));a.cancel_smart_gesture()
        self.assertIsNone(a.smart_first);self.assertIsNone(a.selection)
    def test_source_row_gutter_tracks_scroll_without_selecting(self):
        a=self.app;a.set_zoom(150);self.root.update()
        a._redraw_pdf_gutter();items=a.pdf_gutter.find_withtag('pdf-row')
        self.assertTrue(items)
        before=a.pdf_gutter.itemcget(items[0],'text')
        a.canvas.yview_moveto(.4);self.root.update();a._redraw_pdf_gutter()
        after=a.pdf_gutter.find_withtag('pdf-row')
        self.assertTrue(after)
        self.assertGreater(int(a.pdf_gutter.itemcget(after[0],'text')),int(before))
        self.assertEqual(a.text_value(),'');self.assertIsNone(a.selection)
        a.goto(1);self.root.update();a._redraw_pdf_gutter()
        self.assertFalse(a.pdf_gutter.find_withtag('pdf-row'))
    def test_manual_edit_conflict_keeps_data_and_geometry(self):
        from unittest.mock import patch
        a=self.app;self.select_amounts();old=a.selection
        a.replace_text('MANUAL')
        l,t,r,b=old;start=self.point((l+r)/2,b);end=self.point((l+r)/2,100/792)
        with patch('app.messagebox.askyesno',return_value=False) as confirm:
            a.select_begin(start);a.select_move(end);a.select_end(end)
            confirm.assert_called_once()
        self.assertEqual(a.selection,old);self.assertEqual(a.text_value(),'MANUAL')

class SourceRowNumbersTest(unittest.TestCase):
    def test_use_pdf_text_rows_not_fixed_grid(self):
        d=PDFDocument(ROOT/'samples/synthetic_statement.pdf')
        try:
            p=d.page(0);rows=p.row_positions
            self.assertEqual(len(rows),25) # document header + 24 data rows
            self.assertTrue(all(a<b for a,b in zip(rows,rows[1:])))
            self.assertAlmostEqual(rows[1]*p.height,58,delta=5)
            self.assertEqual(d.page(1).row_positions,())
        finally:d.close()
    def test_highlight_only_actual_selected_source_rows(self):
        d=PDFDocument(ROOT/'samples/synthetic_statement.pdf')
        try:
            p=d.page(0);rect=(420/612,50/792,560/612,650/792)
            self.assertEqual(p.selected_rows(rect,smart=True),tuple(range(2,26)))
            self.assertEqual(p.selected_rows(rect,smart=False),tuple(range(2,26)))
            self.assertEqual(p.selected_rows((.99,0,1,1),smart=True),())
        finally:d.close()
    def test_zoom_scroll_and_dense_rows(self):
        from smart_selection import visible_row_labels
        rows=(.1,.2,.21,.3,.7)
        self.assertEqual(visible_row_labels(rows,100,16,0,100),((1,26.),(2,36.),(4,46.),(5,86.)))
        self.assertEqual(visible_row_labels(rows,200,16,30,60),((1,6.),(2,26.),(4,46.)))
