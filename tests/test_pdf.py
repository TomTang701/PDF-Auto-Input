import unittest
from pathlib import Path
import tempfile
from reportlab.pdfgen import canvas
from tests.make_sample import AMOUNTS
from pdf_extract import PDFDocument, normalize_selection

ROOT = Path(__file__).resolve().parents[1]
class PDFTests(unittest.TestCase):
    def setUp(self):
        self.doc = PDFDocument(ROOT / "samples/synthetic_statement.pdf")
    def tearDown(self):
        self.doc.close()
    def test_exact_amounts(self):
        view = self.doc.page(0)
        self.assertEqual(view.extract((420/612, 50/792, 560/612, 650/792)).splitlines(), AMOUNTS)
    def test_zoom_scroll(self):
        view = self.doc.page(0)
        for scale in (0.75, 1, 1.5, 2):
            im = view.render(scale)
            w,h = im.size
            scroll = 230 * scale
            rect = normalize_selection((420/612*w, 50/792*h-scroll, 560/612*w, 650/792*h-scroll), (0, -scroll), (w,h))
            self.assertEqual(view.extract(rect).splitlines(), AMOUNTS)
    def test_blank_page(self):
        self.assertFalse(self.doc.page(1).has_text)
        self.assertEqual(self.doc.page(1).extract((0,0,1,1)), "")
    def test_multiword_space(self):
        self.assertIn("Example transaction 01", self.doc.page(0).extract((150/612, 50/792, 320/612, 80/792)))
    def test_reverse_selection_clamped(self):
        self.assertEqual(normalize_selection((130,160,-5,-5),(10,10),(100,100)), (0,0,1,1))
    def test_cropped_page(self):
        import pypdfium2 as pdfium
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"source.pdf"
            c=canvas.Canvas(str(f),pagesize=(300,400))
            c.drawString(75,300,"$1,000.00"); c.drawString(200,300,"Other"); c.save()
            d=pdfium.PdfDocument(str(f))
            page=d[0]; page.set_cropbox(50,100,250,350); page.close()
            out=Path(tmp)/"cropped.pdf"; d.save(str(out)); d.close()
            doc=PDFDocument(out)
            try:
                p=doc.page(0)
                self.assertEqual(p.extract((0,0,.55,1)), "$1,000.00")
            finally: doc.close()
    def test_rotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/"rotated.pdf"
            c = canvas.Canvas(str(f), pagesize=(300,400))
            c.setPageRotation(90)
            c.saveState(); c.translate(400,0); c.rotate(90)
            c.drawString(40,230,"Date"); c.drawString(200,230,"123.45")
            c.drawString(40,200,"Other"); c.drawString(200,200,"-9.00")
            c.restoreState(); c.save()
            d = PDFDocument(f)
            try:
                p = d.page(0)
                # Values must be located in the rotated rendered view, not native PDF coordinates.
                self.assertIn("123.45", p.extract((0,0,1,1)))
                self.assertEqual(p.extract((190/p.width, 0, 270/p.width, 1)), "123.45\n-9.00")
            finally: d.close()
if __name__=='__main__': unittest.main()
