"""Static verification only. These tests do not execute a Windows PE."""
import hashlib
from pathlib import Path
import struct
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/"dist"

@unittest.skipUnless((DIST/"PDF_Auto_Input.exe").exists(),"Portable distribution not present")
class PortableTests(unittest.TestCase):
    def test_pe_and_launcher_archive(self):
        exe=DIST/"PDF_Auto_Input.exe"
        data=exe.read_bytes()
        self.assertEqual(data[:2],b"MZ")
        offset=struct.unpack_from("<I",data,0x3c)[0]
        self.assertEqual(data[offset:offset+4],b"PE\0\0")
        self.assertEqual(struct.unpack_from("<H",data,offset+4)[0],0x8664)
        self.assertIn(b'<launcher_dir>\\python\\pythonw.exe',data)
        with zipfile.ZipFile(exe) as z:
            self.assertIsNone(z.testzip())
            compile(z.read("__main__.py"),"__main__.py","exec")
        digest=hashlib.sha256(data).hexdigest()
        self.assertIn(digest,(DIST/"MANIFEST.txt").read_text())
    def test_bundled_runtime_and_sources(self):
        for name in ("app.py","pdf_extract.py","input_engine.py","win_input.py","workbench.py","i18n.py","key_actions.py","smart_selection.py","source_tracking.py","updater.py","update_ui.py","ui_layout.py","guide_ui.py","pdf_tools.py","update_notice.py"):
            self.assertEqual((ROOT/name).read_bytes(),(DIST/"app"/name).read_bytes())
        for img in (ROOT/"guide_assets").rglob("*.png"):
            self.assertEqual(img.read_bytes(),(DIST/"app"/img.relative_to(ROOT)).read_bytes())
        for rel in ("python/pythonw.exe","python/python312.dll","python/vcruntime140.dll",
                    "python/DLLs/_tkinter.pyd","python/DLLs/tcl86t.dll","python/DLLs/tk86t.dll",
                    "python/DLLs/zlib1.dll","python/tcl/tcl8.6/init.tcl","python/tcl/tk8.6/tk.tcl",
                    "python/Lib/site-packages/pypdfium2_raw/pdfium.dll",
                    "python/Lib/site-packages/PIL/_imaging.cp312-win_amd64.pyd",
                    "python/Lib/site-packages/tkinterdnd2/tkdnd/win-x64/libtkdnd2.10.3.dll"):
            self.assertTrue((DIST/rel).is_file(),rel)
        self.assertGreater(len(list((DIST/"licenses").rglob("*.txt"))),10)
