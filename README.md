# PDF Auto Input

**A small offline Windows utility for extracting precisely what you select from a PDF, reviewing the rows, and typing them into another desktop application.**

Designed for repetitive financial and spreadsheet data entry, without sending documents to the cloud or relying on clipboard injection. It extracts the existing PDF text layer; it does not use OCR.

[中文使用说明](README.zh-CN.md) · [Windows acceptance checklist](docs/WINDOWS_TEST.md) · [Release notes](CHANGELOG.md) · [Download releases](https://github.com/TomTang701/PDF-Auto-Input/releases)

## Features

| Capture & review | Keyboard input |
| --- | --- |
| Rectangle selection using PDF character coordinates | Automatic or manual row-by-row input |
| Scroll, zoom, page navigation and rotation-aware extraction | Enter, Double Enter, Down, NumPad Down, NumPad 2, Tab, None |
| Append selections across pages or apply an existing rectangle to a page range | Adjustable character and row delays, countdown, start row |
| Non-copyable line-number gutter and active-row highlight | Global configurable F1–F11 shortcuts |
| Read-only row review, amount subtotal, duplicate and non-amount alerts | Foreground target guard, pause, stop and checked checkpoint resume |
| No automatic modification of raw data | Local, nonsensitive presets for Sage 50, Excel and Notepad |

## Quick start (Windows x64)

1. Download the folder-portable ZIP from Releases and **extract the entire archive**.
2. Double-click `PDF_Auto_Input/dist/PDF_Auto_Input.exe`. Keep its bundled `python/` and `app/` folders adjacent.
3. Open `samples/synthetic_statement.pdf`. Drag a rectangle around a column and review the extracted data.
4. Focus the destination application's first editable field. Default hotkeys: **F8** start/next, **F9** pause/resume, **F10** stop.
5. Test on Notepad, Excel, or the provided synthetic key-test window before using actual records.

Double Enter sends two distinct Enter events 200 ms apart; the configured row delay runs afterward. Unlike a blocking double-key burst, the engine checks stop requests and foreground focus between the two events.

## Build from source

Use Python 3.12 x64 on Windows. The optional `build.bat` installs pinned dependencies in a local virtual environment, runs tests, and builds a single-file executable with PyInstaller. The included folder-portable release does not require a separately installed Python interpreter.

```bat
py -3.12-64 -m venv .venv-win
.venv-win\Scripts\python -m pip install -r requirements-dev.txt
.venv-win\Scripts\python -m unittest discover -v
.venv-win\Scripts\python app.py
```

## Architecture
- `pdf_extract.py`: PDFium geometry and original text selection.
- `workbench.py`: multi-page capture, numeric review and local preferences.
- `input_engine.py`: nonblocking, testable row/character/action state machine.
- `win_input.py`: Win32 SendInput and RegisterHotKey adapter.
- `app.py`: Tk desktop interface; visual line numbers stay separate from data.

## Verification and limits

The v0.2 Linux verification run executed 38 tests: 37 passed and 1 GUI test skipped because the environment has no desktop. Windows PE and runtime files were statically checked; the specific Windows UI, physical key behavior, Excel and Sage 50 integration require real Windows acceptance. A portable launcher is provided rather than claiming a Windows-native single-file build has already run.

The tool deliberately avoids automatic tax/accounting decisions. Review extracted amounts, duplicated values, page layouts and destination focus. It may pause if the original target window changes, but cannot guarantee that the intended cell within the same window remains focused. No attempt is made to bypass Windows privilege restrictions.

Third-party acknowledgements and distribution notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The repository never includes real customer financial documents.
