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
    def test_description_column_never_inserts_spaces_inside_digits(self):
        view = self.doc.page(0)
        only = (150/612, 280/792, 300/612, 370/792)
        both = (42/612, 280/792, 300/612, 370/792)
        expected = [f"Example transaction {i:02d}" for i in range(10,14)]
        all_expected = [f"Example transaction {i:02d}" for i in range(1,25)]
        for smart in (False, True):
            with self.subTest(smart=smart):
                extract = lambda rect: view.extract_with_locations(rect, smart)[0]
                self.assertEqual(extract(only).splitlines(), expected)
                for zoom in (.5,1,1.75,3):
                    w,h=view.render(zoom).size
                    # Translated scroll origin must not change the selected characters.
                    ox,oy=-123,-314
                    x1,y1,x2,y2=only
                    rect=normalize_selection((ox+x1*w,oy+y1*h,ox+x2*w,oy+y2*h),(ox,oy),(w,h))
                    self.assertEqual(extract(rect).splitlines(),expected)
                self.assertEqual(extract(both).splitlines(),
                                 [f"2026-01-{i:02d} {s}" for i,s in zip(range(10,14),expected)])
                self.assertEqual(extract((150/612,50/792,320/612,650/792)).splitlines(),all_expected)
    def test_narrow_glyphs_and_real_word_spaces(self):
        from reportlab.pdfbase.pdfmetrics import stringWidth
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"spacing.pdf"
            c=canvas.Canvas(str(f),pagesize=(300,300))
            c.setFont("Helvetica",11)
            c.drawString(25,260,"II 11 $11.11 1 1")
            c.drawString(25,230,"A B")
            c.drawString(25,200,"1111")
            c.drawString(25+stringWidth("1111","Helvetica",11)+8,200,"2222")
            c.drawString(25,170,"word")
            c.drawString(25+stringWidth("word","Helvetica",11)+3.5,170,"next")
            c.save()
            doc=PDFDocument(f)
            try:
                page=doc.page(0)
                for smart in (False,True):
                    with self.subTest(smart=smart):
                        self.assertEqual(page.extract_with_locations((0,0,1,1),smart)[0],
                            "II 11 $11.11 1 1\nA B\n1111 2222\nword next")
            finally:doc.close()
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
