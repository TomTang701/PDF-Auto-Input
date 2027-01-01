# PDF Auto Input

**A small local Windows utility for extracting precisely what you select from a PDF, reviewing the rows, and typing them into another desktop application.**

Designed for repetitive financial and spreadsheet data entry, without sending documents to the cloud or relying on clipboard injection. It extracts the existing PDF text layer; it does not use OCR. Character spacing uses typographic advance geometry to preserve contiguous digits (e.g. 11) without adding unintended spaces. A non-blocking selection-edge advisory flags materially clipped glyphs or excluded smart tokens; review the original, since no heuristic can guarantee complete text.

[![PDF Auto Input v0.9.6 smart selection, highlighted PDF rows and extracted amounts](docs/images/app-preview-v0.9.6.png)](docs/images/app-preview-v0.9.6.png)

*Actual Windows GUI; synthetic example data only.*

[中文使用说明](README.zh-CN.md) · [Windows acceptance checklist](docs/WINDOWS_TEST.md) · [Release notes](CHANGELOG.md) · [Download releases](https://github.com/TomTang701/PDF-Auto-Input/releases)

## Features

| Capture & review | Keyboard input |
| --- | --- |
| Free rectangle or editable two-point smart selection using PDF coordinates | Automatic or manual row-by-row input |
| Scroll, zoom, page navigation and rotation-aware extraction | Single Enter, Double Enter, Tab, Down, Custom, None |
| Append next page or batch a rectangle across a selected page range with preview | Adjustable character, row, inter-key and pre-input delays, countdown, start row |
| Non-copyable line numbers, exact source-row navigation and run marks | Global configurable F1–F11 shortcuts |
| Read-only review with explicit date / amount / text checks and source page numbers | Foreground and text-field guard, immediate stop |
| No automatic modification of raw data | Saved custom sequence and nonsensitive PDF templates |

## Quick start (Windows x64)

1. **Recommended:** [download the standalone Windows x64 EXE](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.9.6/PDF_Auto_Input_v0.9.6_Windows_x64.exe) and double-click it. No other files or Python installation are required.
2. **Optional fallback:** [download the portable ZIP](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.9.6/PDF_Auto_Input_v0.9.6_Windows_x64.zip), extract the entire archive, then double-click `PDF_Auto_Input/dist/PDF_Auto_Input.exe`. Only this folder-based launcher needs its adjacent `python/` and `app/` folders.
3. Open a PDF (optionally use `samples/synthetic_statement.pdf` from the ZIP), drag a rectangle around a column and review extracted data.
4. Focus the destination application's first editable field. Default hotkeys: **F8** start/next, **F10** stop. With confirmation enabled (default), press F8 twice for each new run. The first press only shows the current action; the second starts the countdown. Manual next-row entry during a run remains one press.
5. Test on Notepad, Excel, or the provided synthetic key-test window before using actual records.

## Selection-edge advisory

An amber **Review selection edge** status flags possible clipping; it never corrects or blocks the extracted text. Adjust the selection or compare the source. Batch preview and templates also report possible edge issues.

[![Actual Windows selection-edge advisory](docs/images/v0.9.6/selection-edge-en.png)](docs/images/v0.9.6/selection-edge-en.png)

## Offline user guide

Click **User guide** in the top bar for twelve navigable, read-only illustrated chapters. The guide uses the current interface language, with separate actual Windows screenshots for English and Simplified Chinese. It follows the current theme, remains fully offline, and is bundled inside the single EXE and folder-portable build. Opening the guide never starts input.

[![Built-in English guide](docs/images/v0.9.6/guide-en.png)](docs/images/v0.9.6/guide-en.png)

[中文图文指南](README.zh-CN.md#内置使用指南)

## Precision selection and PDF search

**Auto loupe** appears next to the pointer during selection and handle adjustment at every supported zoom. Hold Alt to preview before the first click or when automatic display is off; the overlay is passive and remains inside the PDF viewport, away from the real pointer. The magnification uses a bounded higher-resolution render when available. The crosshair does not alter capture geometry. Release Alt, finish/cancel the gesture or leave the PDF to hide it. Disable Auto loupe to use only manual preview. Manual Alt follows physical mouse movement; modifier keys such as Num Lock cannot trigger a loupe.

[![Actual selection magnifier](guide_assets/en/loupe.png)](guide_assets/en/loupe.png)

**Find…** (Ctrl+F) searches the existing PDF text layer across pages, case-insensitively. Enter a phrase, click Find, and navigate with the previous/next arrows or Enter/Shift+Enter. A purple outline marks the current exact match. Close × to clear; queries are not stored. Large documents are processed page by page, with visible status and a 10,000-result ceiling. If additional matches exceed the ceiling or a page could not be read, a localized warning remains visible even after changing the language. Search does not copy or modify editor text.

[![Actual PDF search and match highlight](guide_assets/en/search.png)](guide_assets/en/search.png)

The guide is now a normal desktop window: resize, minimize or maximize it while referring to the main program.

## Refined workspace

The compact header and responsive PDF/editor toolbars wrap with available width. Drag the divider between panes to favor PDF preview or text editing; the app remembers the chosen split. The row-action and mode controls remain directly visible, along with Start/Stop, current action and progress. Timing and range settings scroll independently; **Advanced settings…** reveals the inter-key delay, before-row delay and optional data cleanup settings without changing their values when collapsed.

[![Actual compact Windows workspace](docs/images/v0.9.6/compact-window.png)](docs/images/v0.9.6/compact-window.png)

[![Actual advanced settings disclosure](docs/images/v0.9.6/advanced-settings.png)](docs/images/v0.9.6/advanced-settings.png)

The selected source row is outlined in amber in the editor gutter; sent, next/current and uncertain partial rows retain their existing distinct colors and marks. A collapsed control never changes the underlying data or input configuration; any enabled blank-row/space cleanup or disabled final action is shown in the footer.

### Appearance

Use the theme selector in the top bar to switch instantly between Default (light), Dark, Windows XP and Windows 7. The latter two are inspired palettes, not old Windows runtimes. The selected theme is remembered. PDF page colors, extraction, input and source links stay unchanged. System-native dialogs still follow Windows settings.

[![Dark theme, actual Windows UI](docs/images/v0.9.6/theme-dark.png)](docs/images/v0.9.6/theme-dark.png)

<details>
<summary>Windows XP and Windows 7-inspired themes, and dark review dialog</summary>

[![XP-inspired theme](docs/images/v0.9.6/theme-xp.png)](docs/images/v0.9.6/theme-xp.png)

[![Aero-inspired theme](docs/images/v0.9.6/theme-aero.png)](docs/images/v0.9.6/theme-aero.png)

[![Dark review window](docs/images/v0.9.6/theme-dark-review.png)](docs/images/v0.9.6/theme-dark-review.png)

</details>

## Optional software updates

If v0.7.0 or a newer standalone version is already installed, use its **Updates… → Check now** to install v0.9.6 without manually downloading the EXE. Starting with v0.7.0, the application checks the public GitHub stable Release in the background at startup (no account or token required). If a newer verified release exists, the **Updates…** button changes to **Update available**; a dialog may appear only when the main application is idle and focused with no document or input. Click **Updates…** any time to check manually, disable startup checks, view release notes, skip a version or defer. From v0.8.2 the dialog selects the current language from publisher-authored bilingual notes and clearly labels a fallback to original notes if a translation is absent. From v0.9.1 a successful standalone update shows a one-time localized new-features notice on the new application; normal relaunches do not show it.

[![Successful upgrade notice](docs/images/v0.9.6/update-notice-en.png)](docs/images/v0.9.6/update-notice-en.png)

[![Actual update dialog showing synthetic release metadata](docs/images/v0.9.6/software-update.png)](docs/images/v0.9.6/software-update.png)

- Standalone EXE: explicitly choose **Update now**, approve download and restart. The complete replacement file is checked against the Release asset's SHA-256 digest and size before the old program exits. The helper keeps a backup until the new GUI acknowledges startup; if replacement or startup fails it attempts to restore the old file. If a file is locked or the directory is unwritable, it will not bypass permissions. Keep the old EXE or any backup and use the release page if needed.
- Folder-portable or source build: use **Open release page** and replace the full folder manually. A onefile update preserves the existing EXE path/name and non-sensitive preferences; save/copy any unsaved text before restarting.
- Checks can be disabled; network errors and unavailable updates never prevent PDF processing or input. Only update metadata and explicitly requested EXE downloads contact GitHub. No PDFs, paths or financial text are uploaded. Release integrity checks are not an Authenticode signature; only download from this official repository.

## Core workflows

The screenshots below are from the actual Windows application using synthetic data. Click any image to open its full-size preview.

### 1. Extract and adjust a PDF column

1. Open a text-based PDF and choose **Free rectangle** (drag) or **Two-point smart** (click one corner, then click the opposite corner). Move the pointer between clicks to preview; press Esc to cancel an unfinished gesture.
2. Smart selection completes whole text tokens using PDF coordinates and majority overlap rather than raster pixels. Text and original source-row numbers are highlighted; numbers in the left gutter are visual only. Review extracted values, especially close adjacent columns.
3. Resize with eight handles or drag the rectangle interior to move. Releasing updates the captured rows. Zooming, scrolling and returning from another page preserve the confirmed rectangle. Click × to close without clearing text.
4. Adjustment replaces the captured block, not an additional copy. Later appended rows are retained when safe; ambiguous manual edits require explicit confirmation (default cancel). Use **Undo** to restore the previous editor content.

The [main window screenshot](docs/images/app-preview-v0.9.6.png) shows a selected amount column, highlighted source rows and the extracted values. The source gutter counts actual text rows including headers; at dense zooms some overlapping labels are omitted without changing their numbers. Irregular columns are not automatically numbered.

### 2. Capture the same column across pages

Draw a selection on a representative page, click **Apply selection to pages…**, and enter a range such as `1-5,8`. The preview shows page numbers, row counts, status and first/last values. Select only valid pages after checking layout consistency; pages with different dimensions or no selected text are skipped. Confirm to apply or cancel without changing input. Enable **Append selections** to keep earlier values; Undo reverses a committed batch.

[![Real batch capture preview with selectable and skipped pages](docs/images/v0.9.6/batch-preview.png)](docs/images/v0.9.6/batch-preview.png)

### 3. Locate the original row and check input progress

Click a line number on the left edge of the extracted-text editor (in the right-hand pane) to jump to its verified PDF page and highlight the original characters with an amber outline. This works for free, smart, template and batch captures. Editing or undoing text, or opening another document, discards the source links rather than guessing locations. The PDF and text remain unmodified.

[![Actual source-row navigation in the Windows application](docs/images/v0.9.6/source-location.png)](docs/images/v0.9.6/source-location.png)

Choose **Append next page** to explicitly reuse the current committed rectangle on the following compatible page and append its values. No text or a different page size leaves the input unchanged. Same-sized layouts may differ; review each result. Use the batch preview for larger ranges.

During input, blue marks the next/current row, green with ✓ marks processed rows, and amber with ! identifies a stopped row where some keys may have been sent. The marks are not proof of acceptance by Sage 50 or Excel. Check the target and manually set Start row before restarting. Editing resets run marks.

### 4. Review dates, amounts or text

Open **Review**. Keep automatic detection or explicitly choose Dates, Amounts or Text. Source page numbers appear only for verified locations. Blank, repeated and invalid-format rows are informational; no correction or inferred missing value is inserted.

[![Read-only review with explicit type selection and PDF source pages](docs/images/v0.9.6/explicit-review.png)](docs/images/v0.9.6/explicit-review.png)

### 5. Generate numbers without a PDF

Click **Generate numbers…**, enter a starting value, increment and row count (1–10,000), then **Generate and replace**. Values `1001 / 1 / 5` generate 1001 through 1005, one per line. Exact decimal and negative increments, including zero, are supported. This replaces the editor contents and resets the row range; Undo restores the old content. Generation never starts input automatically.

[![Number generation with start, increment and row count](docs/images/v0.9.6/number-generator.png)](docs/images/v0.9.6/number-generator.png)

### Add missing years to dates

Click **Add year…** above the editor. Choose a four-digit year (the current year is the default), select year last (default) or year first, preview the affected-row count and example, and click **Complete**. Use **Save settings** to save the year and position without changing existing input. For example, selecting 2026 changes a row of `12/31` into `12/31/2026` or `2026/12/31`. Only valid whole US M/D rows are altered; existing year dates, invalid dates, amounts, blank rows and other text stay unchanged. Undo is available, the selected input range is preserved, and automatic date detection still applies. As with manual edits, original source links are cleared.

[![Actual date-year completion dialog](guide_assets/en/date-year.png)](guide_assets/en/date-year.png)

**Auto year** is next to Add year… and defaults to off. Enable it to complete new PDF selections (including smart adjustments, templates and batch captures) or whole-row pastes instantly using the saved year and position. All nonblank rows in the incoming batch must be valid dates, with at least one missing year; mixed or invalid batches are unchanged. Manual edits, partial-line pastes and F8 never trigger conversion. Source-row links stay available, and Copy selection still copies the raw PDF text. Undo first removes the automatic year additions. The setting is remembered.

[![Actual automatic date completion from a synthetic PDF](docs/images/v0.9.6/auto-year-en.png)](docs/images/v0.9.6/auto-year-en.png)

### 6. Build a custom row action

Choose **Custom** under **After each row**, then **Edit sequence…**. Click **Add** and press one key, repeat for each additional key, then use **Move up**, **Move down** or **Remove** to adjust its order. Save the sequence and key gap. Example: `Enter → Tab → Down`. The sequence supports up to 20 standard keys. System keys, modifier chords and the active start/stop hotkeys are rejected; NumPad keys check Num Lock. Capture operates only in the focused editor, not through background key logging.

[![Custom row-action sequence with reorder and key gap controls](docs/images/v0.9.6/custom-sequence.png)](docs/images/v0.9.6/custom-sequence.png)

### 7. Confirm and start without losing target focus

1. Select the destination field in the other application. Press **F8** once. The non-interactive reminder next to the mouse shows the actual row action, without taking focus.
2. Press **F8** again without moving the mouse to start the configured countdown. Moving the pointer, detectable focus change, text/settings change or F10 cancels confirmation. Manual next-row input during a run needs only one F8. **F10** immediately stops.
3. Both **Auto Double Enter for date rows** and **Confirm start with two hotkey presses** are enabled independently by default; date-only inputs automatically select Double Enter. Disable the second checkbox for a one-press start. No F7 binding is reserved.

[![Actual two-press start reminder above an isolated synthetic Windows target](docs/images/v0.9.6/start-confirmation.png)](docs/images/v0.9.6/start-confirmation.png)

## Other controls

- **Row actions:** Single Enter, Double Enter, Tab, Down, Custom, None. Double Enter sends distinct key events; Key gap defaults to 200 ms and the row delay runs afterward. Before row provides extra field-preparation time. Default countdown is 1 second; delays are adjustable.
- **Review:** Read-only date, amount and text context with amount subtotal and possible repeat/non-amount alerts. Original values are not rewritten. Start/End row are inclusive original editor row numbers; End row 0 means all.
- **Templates:** Save normalized selection geometry, page size and nonsensitive input settings for compatible pages. Explicitly apply and review before F8. The program rejects mismatched page sizes.
- **Preferences:** Language (English / 简体中文), selection mode, hotkeys, custom sequence, delays, zoom, date detection and cleanup are remembered. PDF paths, editor data, current selection, row bounds and pending confirmation are never saved. The settings panel scrolls independently, with Start/Stop visible.
- **Safety:** The original target window is monitored, but Windows may not expose individual spreadsheet cells. After a stop, check for partially typed values and choose the correct Start row before restarting. There is no automatic resume or replay. Test with synthetic data before financial records.

For historical version details, see the [changelog](CHANGELOG.md). This version deliberately keeps a simple single-column workflow.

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
- `smart_selection.py`: guarded editable selection geometry, capture replacement and visual row labels.
- `workbench.py`: multi-page capture, numeric review and local preferences.
- `source_tracking.py`: session-only exact source links for captured input rows.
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

v0.9.6: see the verified build and regression outcomes in the [test report](docs/TEST_REPORT.md). The CI workflow tests release-candidate branches and PRs to main; direct main promotion uses the same verified commit without duplicate builds. Local tests run before candidate commits. See the [Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions) and release notes for native GUI, PyInstaller build and packaged-launch verification. Real SendInput behavior and Excel/Sage integration still require user acceptance.

The tool deliberately avoids automatic tax/accounting decisions. Review extracted amounts, duplicated values, page layouts and destination focus. It stops if the original target window changes, but cannot guarantee that the intended cell within the same window remains focused. No attempt is made to bypass Windows privilege restrictions.

Third-party acknowledgements and distribution notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The repository never includes real customer financial documents.
