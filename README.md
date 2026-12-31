# PDF Auto Input

**A small offline Windows utility for extracting precisely what you select from a PDF, reviewing the rows, and typing them into another desktop application.**

Designed for repetitive financial and spreadsheet data entry, without sending documents to the cloud or relying on clipboard injection. It extracts the existing PDF text layer; it does not use OCR.

[![PDF Auto Input v0.5.0 smart selection, highlighted PDF rows and extracted amounts](docs/images/app-preview-v0.5.0.png)](docs/images/app-preview-v0.5.0.png)

*Actual Windows GUI; synthetic example data only.*

[中文使用说明](README.zh-CN.md) · [Windows acceptance checklist](docs/WINDOWS_TEST.md) · [Release notes](CHANGELOG.md) · [Download releases](https://github.com/TomTang701/PDF-Auto-Input/releases)

## Features

| Capture & review | Keyboard input |
| --- | --- |
| Free rectangle or editable two-point smart selection using PDF coordinates | Automatic or manual row-by-row input |
| Scroll, zoom, page navigation and rotation-aware extraction | Single Enter, Double Enter, Tab, Down, Custom, None |
| Append selections across pages or apply an existing rectangle to a page range with cancellable preview | Adjustable character, row, inter-key and pre-input delays, countdown, start row |
| Non-copyable line-number gutter and active-row highlight | Global configurable F1–F11 shortcuts |
| Read-only row review, amount subtotal, duplicate and non-amount alerts | Foreground target guard and immediate stop |
| No automatic modification of raw data | Saved custom sequence and nonsensitive PDF templates |

## Quick start (Windows x64)

1. **Recommended:** [download the standalone Windows x64 EXE](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.5.0/PDF_Auto_Input_v0.5.0_Windows_x64.exe) and double-click it. No other files or Python installation are required.
2. **Optional fallback:** [download the portable ZIP](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.5.0/PDF_Auto_Input_v0.5.0_Windows_x64.zip), extract the entire archive, then double-click `PDF_Auto_Input/dist/PDF_Auto_Input.exe`. Only this folder-based launcher needs its adjacent `python/` and `app/` folders.
3. Open a PDF (optionally use `samples/synthetic_statement.pdf` from the ZIP), drag a rectangle around a column and review extracted data.
4. Focus the destination application's first editable field. Default hotkeys: **F8** start/next, **F10** stop. With confirmation enabled (default), press F8 twice for each new run. The first press only shows the current action; the second starts the countdown. Manual next-row entry during a run remains one press.
5. Test on Notepad, Excel, or the provided synthetic key-test window before using actual records.

By default, both **Auto Double Enter for date rows** and **Confirm start with two hotkey presses** are enabled independently. Date-only input automatically selects Double Enter; mixed/non-date input defaults to Single Enter when automatic date detection is enabled. The first F8 shows the actual row action next to the pointer without activating or clicking the popup. Press F8 again without moving the mouse to confirm; pointer movement, detectable external focus change, text/settings change or F10 cancels confirmation. Disable the second checkbox for one-press startup. No F7 shortcut is reserved.

Local preferences remember selection mode, language, hotkeys, custom sequences, input mode, delays, zoom, automatic date detection, two-press confirmation, cleanup options and append setting. The explicitly selected row action is retained with auto-date disabled; date detection reclassifies new input when enabled. Source PDF paths, extracted text, row bounds and pending confirmation are never saved. Settings are validated and saved on close to the existing local preferences file. Windows may not expose an application's individual spreadsheet cell; verify the destination before input.

Double Enter sends two distinct Enter events with a configurable key gap (default 200 ms); the configured row delay runs afterward. Set **Before row** if the destination needs more time to prepare a field. **Custom** supports 1–20 standard keyboard keys. Click Add, press one key, and it is appended immediately. Repeat only when you want to add another key; use Move up / Move down / Remove, then Save sequence. The focused editor does not monitor keys in the background. Modifier chords, system keys and the active Start/Stop hotkeys are rejected. NumPad digit/arrow keys check Num Lock. Save the sequence and inter-key delay for reuse. Unlike a blocking double-key burst, the engine checks stop requests and foreground focus between the two events.

## v0.5.0: precision selection

- Choose **Free rectangle** (the original drag behavior) or **Two-point smart** in Selection mode. Click one corner, move the pointer to preview, then click the opposite corner. Escape cancels an incomplete gesture.
- Smart mode highlights whole text tokens selected by majority overlap; a partial neighboring token is excluded. PDF coordinates, not raster pixels, determine the result. Always review the highlighted text and extracted rows, especially tightly spaced columns.
- Drag any of eight handles to resize, or drag the interior to move the persistent rectangle. Releasing updates the captured text; **×** closes the selection without deleting the text. Zoom and scroll preserve geometry; navigating away hides a committed selection and returning restores it. Open a new document to clear old geometry.
- Adjusting a capture replaces its original block, preserving subsequently appended rows when the original editor content still matches. If manual edits or other changes make replacement ambiguous, the default choice is to keep the current text and old rectangle. Undo restores prior editor data. No selection geometry or document text is persisted to preferences.
- A separate, read-only PDF row-number gutter follows actual text baselines and scroll/zoom, counting all visible text rows including headers. At dense zooms overlapping labels are omitted without renumbering. Selected source rows are highlighted in the gutter, in either selection mode. Row numbers cannot be captured or copied; irregular PDF columns are not automatically numbered.
- The selected mode is remembered. Existing modes, input shortcuts and date detection remain unchanged; input cannot start during an unfinished two-point selection.

## v0.4.0: confirm without losing focus

- Two-press F8 confirmation (default on) with a non-interactive, mouse-positioned mode reminder.
- Mouse movement, detectable focus change, text/settings change, or F10 clears the pending first press. No extra mouse click and no F7 binding.
- Independent automatic date detection (default on), plus expanded local configuration persistence.

## v0.3.2: number generation

Click **Generate numbers…** above the input editor. Enter a starting value, step and row count (1–10,000), then choose **Generate and replace**. For example, 1001 / 1 / 5 creates 1001 through 1005, one per line. Negative and decimal steps work without floating-point rounding. The replacement is undoable, resets the input range and defaults to Single Enter; it never starts keyboard output. Review the numbers before pressing F8.

## v0.3.1 usability improvements

- Six basic row actions; keyboard-driven single-key capture for custom sequences. Default countdown is 1 second and adjustable.
- The settings panel has its own scrollbars, independently of the PDF preview; Start / Stop / progress stay visible at the bottom of a smaller window.
- Review detects amount, date or general-text context and shows relevant informational hints without changing the original text.
- Removed the redundant preset UI; saved legacy preference data remains intact and templates can still be reused.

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

- After Stop or Completed, a new run starts from the configured Start row using the chosen one/two-press confirmation setting. There is no pause/resume hotkey.
- Stopping or changing the target window ends the run. Check any partially entered row and set Start row before starting again. No automatic replay or continuation occurs.
- Batch capture previews each page, lets you select valid pages, cancel without changing the editor, and Undo a committed batch. A different layout with the same page size still needs human review.
- Amount review handles common negative currency formats, flags equal decimal values and repeats; it does not rewrite or remove data. Subtotals include recognized numeric entries only.
- Opening another PDF retains prior text but requires an explicit review, edit, or fresh selection before starting if not in Append mode.

## Verification and limits

For v0.3.1, see the release's verified local and Windows test results. See the release notes for Windows CI, native repeated F8 and packaged executable startup results. The CI workflow tests release-candidate branches and PRs to main; direct main promotion uses the same verified commit without duplicate builds. Local tests run before candidate commits. See the [Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions) and release notes for native GUI, PyInstaller build and packaged-launch verification. Real SendInput behavior and Excel/Sage integration still require user acceptance.

The tool deliberately avoids automatic tax/accounting decisions. Review extracted amounts, duplicated values, page layouts and destination focus. It stops if the original target window changes, but cannot guarantee that the intended cell within the same window remains focused. No attempt is made to bypass Windows privilege restrictions.

Third-party acknowledgements and distribution notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The repository never includes real customer financial documents.
