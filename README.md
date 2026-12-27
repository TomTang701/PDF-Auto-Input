# PDF Auto Input

**A small offline Windows utility for extracting precisely what you select from a PDF, reviewing the rows, and typing them into another desktop application.**

Designed for repetitive financial and spreadsheet data entry, without sending documents to the cloud or relying on clipboard injection. It extracts the existing PDF text layer; it does not use OCR.

[中文使用说明](README.zh-CN.md) · [Windows acceptance checklist](docs/WINDOWS_TEST.md) · [Release notes](CHANGELOG.md) · [Download releases](https://github.com/TomTang701/PDF-Auto-Input/releases)

## Features

| Capture & review | Keyboard input |
| --- | --- |
| Rectangle selection using PDF character coordinates | Automatic or manual row-by-row input |
| Scroll, zoom, page navigation and rotation-aware extraction | Enter, Double Enter, Down, NumPad Down, NumPad 2, Tab, custom sequences, None |
| Append selections across pages or apply an existing rectangle to a page range with cancellable preview | Adjustable character, row, inter-key and pre-input delays, countdown, start row |
| Non-copyable line-number gutter and active-row highlight | Global configurable F1–F11 shortcuts |
| Read-only row review, amount subtotal, duplicate and non-amount alerts | Foreground target guard and immediate stop |
| No automatic modification of raw data | Local, nonsensitive presets for Sage 50, Excel and Notepad |

## Quick start (Windows x64)

1. Download the folder-portable ZIP from Releases and **extract the entire archive**.
2. Double-click `PDF_Auto_Input/dist/PDF_Auto_Input.exe`. Keep its bundled `python/` and `app/` folders adjacent.
3. Open `samples/synthetic_statement.pdf`. Drag a rectangle around a column and review the extracted data.
4. Focus the destination application's first editable field. Default hotkeys: **F8** start/next, **F10** stop. Press F8 again after a completed run; no restart dialog.
5. Test on Notepad, Excel, or the provided synthetic key-test window before using actual records.

By default the row action is Enter. When every non-empty input row is a valid calendar date, the two default-checked options **Auto Double Enter for date rows** and **Confirm before switching (date popup)** offer a concise, one-time choice of **Double Enter** or **Single Enter**. Closing the dialog keeps Single Enter. Uncheck only confirmation to select Double Enter automatically without a popup. Uncheck automatic detection to disable confirmation (grayed out) and use Enter as the default; manually selected row actions remain available. A fresh replacement selection or Clear starts a new batch; edits and repeated F8 runs do not re-open a decided prompt. Blank rows are not removed.

Double Enter sends two distinct Enter events with a configurable key gap (default 200 ms); the configured row delay runs afterward. Set **Before row** if the destination needs more time to prepare a field. **Custom** supports 1–20 keys through an Add / Move up / Move down / Remove sequence editor; save the sequence and inter-key delay for reuse. Supported keys: Enter, Down, NumPad Down, NumPad 2, Tab. Unlike a blocking double-key burst, the engine checks stop requests and foreground focus between the two events.

## v0.3 improvements

- Choose **English / 简体中文** at the top of the window. The language is remembered, and changing it never touches the input data or canonical key settings.
- **Start row / End row** use original source row numbers (inclusive); 0 for End row means through the last row. A fresh replacement/clear resets the range; repeated F8 uses the existing range.
- **Templates…** saves a normalized PDF rectangle with its page size and nonsensitive input settings. On a compatible page, explicitly apply a saved template and review extracted text before F8. Different page size is rejected; no document paths or text are stored.
- Date confirmation is centered within the main window as it moves or resizes. The automatic/date-confirmation checkboxes and manual row action are unchanged.
- The single-column workflow remains the default. Multi-column alignment is deferred until it can be verified without increasing risk in financial data entry.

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
- `i18n.py`: independent English / Simplified Chinese UI catalog.
- `input_engine.py`: nonblocking, testable row/character/action state machine.
- `win_input.py`: Win32 SendInput and RegisterHotKey adapter.
- `app.py`: Tk desktop interface; visual line numbers stay separate from data.

## Safety and review

- F8 starts a new run after Stop or Completed from the configured Start row. There is no restart popup and no pause/resume hotkey.
- Stopping or changing the target window ends the run. Check any partially entered row and set Start row before starting again. No automatic replay or continuation occurs.
- Batch capture previews each page, lets you select valid pages, cancel without changing the editor, and Undo a committed batch. A different layout with the same page size still needs human review.
- Amount review handles common negative currency formats, flags equal decimal values and repeats; it does not rewrite or remove data. Subtotals include recognized numeric entries only.
- Opening another PDF retains prior text but requires an explicit review, edit, or fresh selection before starting if not in Append mode.

## Verification and limits

For v0.3.0, see the release's verified local and Windows test results. See the release notes for Windows CI, native repeated F8 and packaged executable startup results. The CI workflow tests release-candidate branches and PRs to main; direct main promotion uses the same verified commit without duplicate builds. Local tests run before candidate commits. See the [Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions) and release notes for native GUI, PyInstaller build and packaged-launch verification. Real SendInput behavior and Excel/Sage integration still require user acceptance.

The tool deliberately avoids automatic tax/accounting decisions. Review extracted amounts, duplicated values, page layouts and destination focus. It stops if the original target window changes, but cannot guarantee that the intended cell within the same window remains focused. No attempt is made to bypass Windows privilege restrictions.

Third-party acknowledgements and distribution notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The repository never includes real customer financial documents.
