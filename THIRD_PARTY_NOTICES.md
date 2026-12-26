# Third-party components / 第三方组件
Runtime has no online dependencies. Packages below are unmodified upstream distributions; original license text and applicable binary dependency notices are in `dist/licenses/` and the Python runtime's own LICENSE and package metadata. `licenses/` also contains the Tcl/Tk/TkDND terms. Do not remove notices when redistributing.

| Component | Version | License / role |
|--|--|--|
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) | 5.13.0 | Apache-2.0 OR BSD-3-Clause; PDFium binary is BSD-style plus binary dependency notices |
| [Pillow](https://github.com/python-pillow/Pillow) | 13.0.0 | MIT-CMU; bitmap display |
| [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) and [TkDND](https://github.com/petasis/tkdnd) | 0.7.0 / 2.10.3 | MIT wrapper, TkDND permissive terms; Windows Explorer drag-drop |
| [CPython](https://github.com/python/cpython), [Python Build Standalone](https://github.com/astral-sh/python-build-standalone) | 3.12.16 / 20261215 | PSF and bundled component notices; Windows x64 portable runtime, includes Tcl/Tk |
| [distlib](https://github.com/pypa/distlib) / [simple_launcher](https://github.com/vsajip/simple_launcher) | 0.4.0 | PSF-style; unmodified Windows GUI launcher stub plus app bootstrap |
| Win32 [SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput) and RegisterHotKey | Windows SDK API | Called through Python ctypes; no copied OS source |
| [PyInstaller](https://github.com/pyinstaller/pyinstaller) | 6.22.0 | GPL with bootloader distribution exception; optional build only |
| [ReportLab](https://www.reportlab.com/) | 4.4.10 | BSD-style; synthetic PDF generation and tests only |

## Selection rationale and maintenance
Checked official repositories, source/API definitions and published package metadata on 2026-12-26. The chosen PDFium/Pillow/TkDND Windows wheels exist for Python 3.12 x64 and were downloaded; installed Linux PDFium implementation was inspected and exercised. The separate Python runtime archive matches the SHA-256 published on GitHub. Exact wheel names and hashes are in `dist/MANIFEST.txt`. The native Windows runtime itself was not executed in this cloud environment.
- PyMuPDF: active, covers rendering/text extraction, AGPL/commercial dual license; PDFium avoids AGPL coupling while providing needed character boxes and coordinate transforms.
- pdfplumber: MIT and actively maintained, strong character geometry and table extraction, but preview rendering also needs a rasterizer. No need for two PDF engines.
- pynput: LGPL-3.0, active; Windows-specific SendInput/scan codes and RegisterHotKey give explicit Num Lock behavior and no keyboard hook dependency.
- CustomTkinter: MIT repository; plain Tk/ttk is simpler, native Windows styling, no extra styling packages.
- PyInstaller: active mature bundler, Windows builds must run on Windows. The delivered folder bundle instead uses a verified portable CPython runtime and the upstream distlib launcher; run build.bat on Windows for the optional one-file build.
