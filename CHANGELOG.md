# Changelog

## v0.9.6 — 2027-01-01

- Opt-in Auto year beside Add year… immediately completes pure valid date-only PDF captures or whole-row pastes, using saved custom year and before/after position.
- Whole mixed or invalid batches remain unchanged. Preserve source locations and raw Copy selection; Undo first removes automatic year additions. Ordinary editing and F8 do not trigger conversion.
- Add explicit Save settings, bilingual screenshots and regression tests.

## v0.9.5 — 2027-01-01

- Add an explicit bilingual editor tool to complete missing years on valid whole US M/D date rows. Custom four-digit year, year-last or year-first output, change-count/example preview and Undo; non-date rows, existing years, invalid dates and whitespace are preserved.
- Remove the automatic selection magnifier’s 100% zoom ceiling. The overlay, Alt preview, opt-out, bounded render cache and original coordinates are preserved.
- Expand date, GUI, zoom/scroll, native Windows mouse and packaged update regression tests.

## v0.9.4 — 2027-01-01

- Preserve PDF search completeness warnings when switching languages; report the result limit only if additional matches actually exist.
- Honor the configured start hotkey in the bilingual confirmation and focus-recovery status.
- Add regression coverage for search cap boundaries, language refresh and configurable start keys; packaged update verification starts from published v0.9.3.
- Generate synthetic update illustrations with a genuinely newer example version, avoiding confusing same-version numbers in the bilingual guide.

## v0.9.3 — 2026-12-31

- Add a localized amber, nonblocking selection-edge advisory for materially cut text and excluded smart tokens. It preserves extraction; templates, append and batch previews show warnings too.
- Stop on unexpected child-control focus changes during a text row; intentional row actions and manual next-row focus remain supported. Coalesce queued hotkeys, prioritizing stop; clear a stale double-start status when confirmation is cancelled.
- Use native no-match preflight for offscreen PDF search and indexed source-row labels for scrolling; avoid redundant same-zoom renders.
- Expand PDF font/spacing, edge, large-document, focus, responsive GUI and native Windows tests.

## v0.9.2 — 2026-12-31

- Infer inter-character gaps from PDFium typographic advance boxes, not ink widths; repeated narrow digits and letters no longer gain spurious spaces. Both free and smart selections use the same geometry-aware gap rule, preserving explicit source spaces and separating genuinely spaced columns.
- Add a bilingual hint for the Alt manual magnifier shortcut.
- Regression tests reproduce the reported 175% single-column example, real word spaces and adjacent columns, both extraction modes and multiple zooms.

## v0.9.1 — 2026-12-30

- Show a localized new-features notice once after verified standalone upgrade, never on normal launch or rollback.
- Auto-loupe opt-out is strict; manual Alt mode follows physical cursor, independent of ambiguous Tk modifier masks.
- Expanded release-gate tests for real Windows mouse/Alt, both selection modes, search and settings, and actual upgraded/relaunched EXE. Cache pip dependencies, skip docs-only PR builds and cancel superseded candidate runs.

## v0.9.0 — 2026-12-30

- Non-interactive 3× selection loupe with low-zoom automatic trigger, optional setting and Alt manual preview; original coordinates remain authoritative.
- Case-insensitive native PDF text search across pages with result navigation, separate highlight, cancellation and explicit result cap.
- User guide is a standard resizable/minimizable/maximizable window, with two new bilingual chapters and matching illustrations.

## v0.8.2 — 2026-12-30

- Built-in offline English/Simplified Chinese guide with nine chapters, scrollable instructions, navigation and language-matched real Windows screenshots, bundled inside both release packages.
- Select language-specific publisher-authored release notes in the update dialog; show the original notes with a localized notice if a translation is unavailable.
- Verify actual previously published v0.8.1 updater transaction and bundled guide assets in Windows CI.

## v0.8.1 — 2026-12-30

- Instant theme selection with four lightweight built-in palettes: default light, dark, Windows XP-inspired and Windows 7 Aero-inspired; saved locally without changing selected PDF or input.
- Clarify that the clickable source-location row numbers are on the left edge of the input text editor.
- Regression-test the actual v0.8.0 standalone updater, startup acknowledgement, staging cleanup and preference preservation.

## v0.8.0 — 2026-12-30

- Refine the local Tk workspace with consistent surface colors, type hierarchy, primary/stop buttons, responsive toolbars and persistent adjustable split.
- Keep row action and mode fixed above independently scrollable timing/range settings; advanced delay and cleanup controls can be collapsed, preserving values.
- Emphasize current action and source row in the editor gutter; preserve all existing input, extraction, shortcuts and updater behavior.

## v0.7.0 — 2026-12-30

- Optional background stable GitHub Release check, with bilingual Update now / Later / Skip this version, a manual check, and persisted startup opt-out.
- Standalone onefile EXE update uses size and SHA-256 verification, a separate temporary helper, backup, GUI-ready acknowledgement and failure rollback; no forced update or elevated privileges.
- Folder-portable and source builds link to release downloads instead of in-place replacement. PDF processing, settings and input behavior remain local; no user documents or financial text are sent.

## v0.6.0 — 2026-12-30

- Click an extracted input row number to locate its exact PDF source, including across captured pages. Links are session-only and invalidated conservatively on manual edits, undo or opening another document.
- Explicit Append next page reuses the committed rectangle without changing the single-column workflow; incompatible or empty pages contribute nothing.
- Read-only completed, next, and uncertain interrupted-row markers report keyboard events, not destination acceptance. Never auto-replay.
- Review can explicitly check dates, amounts or text and shows known source page numbers. No edits or missing-value inference.
- Avoid redundant glyph formatting during selection preview, repeated selected-row calculations while scrolling, and unchanged status widget writes.

## v0.5.0 — 2026-12-30

- Add two-point smart selection with original-coordinate word highlighting, eight resize handles, movement, explicit close and per-page restoration. Original free rectangle mode remains the default.
- Adjust captures without duplicate appends; preserve later appended rows when safe and require explicit confirmation for conflicting edits. Escape cancels unfinished gestures; input cannot start during a gesture.
- Add a non-selectable source PDF row-number gutter following actual text coordinates, with stable numbers at every zoom and scroll position and actual selected-row highlighting.
- Remember selection mode locally, never document paths, selected text or active geometry. Smart extraction preserves original punctuation and explicit internal spaces.

## v0.4.0 — 2026-12-30

- Optional two-press Start hotkey confirmation, enabled by default: non-activating reminder at the pointer; second press starts if cursor, detectable focus, configured action and data are unchanged. Mouse movement or Stop resets confirmation.
- Auto Double Enter date detection is independent, enabled by default. No F7 registration.
- Persist validated nonsensitive settings on close in the existing preferences file; never persist source file paths or input text.

## v0.3.2 — 2026-12-30

- Add a bilingual, centered number generator to the input editor: initial value, increment, and row count. Exact decimal arithmetic supports zero and negative increments; result is editable, undoable, and never auto-types.
- Retain all v0.3.1 controls and previously merged fixes; no major workflow changes.

## v0.3.1 — 2026-12-26

- Simplify default row actions to Single Enter, Double Enter, Tab, Down, Custom and None. Legacy combinations still work in templates via Custom.
- Custom Add captures exactly one focused standard keyboard key and appends it; edit order or remove keys, then save. No background keyboard capture; active control hotkeys and modifier chords rejected.
- Scrollable responsive settings region with fixed Start/Stop/progress; default countdown 1 second.
- Remove redundant preset UI without deleting saved legacy preference data; preserve templates and custom sequence.
- Context-aware review for dates, amounts and general text; no data changes.
- README includes real Windows GUI screenshot with synthetic PDF and amounts.

## v0.3.0 — 2026-12-26

- Custom sequence editor: add, reorder, remove and persist up to 20 supported keys and the key gap.
- Live English / Simplified Chinese UI switch, remembered locally; raw input and canonical actions remain unchanged.
- Inclusive Start / End row bounds; 0 for End row means through the last source row. Reset bounds on fresh replacement/clear.
- Reusable PDF selection templates store normalized geometry and nonsensitive input settings; validate page size and require user review before starting.
- Aggregate v0.2.3.1: center the date confirmation inside the main application window, retaining both choices and the existing checkbox behavior.
- Keep the simple single-column workflow. Multi-column alignment is deferred until separately validated.

## v0.2.3 — 2026-12-26

- Default to Single Enter; suggest Double Enter only when all non-empty input rows match valid date formats.
- Concise dialog with Single Enter and Double Enter buttons; closing it keeps Single Enter. Two dependent checkboxes, both enabled by default: disable automatic detection for Single Enter by default, or disable confirmation for silent date-based switching.
- Preserve raw text, manual row actions and repeat F8 behavior; no repeated dialog for the same batch.
- Cancel scheduled line-number redraws on window close to prevent stale Tk callbacks.

## v0.2.2 — 2026-12-26

- Restore smooth repeat entry: F8 starts again after a completed or stopped run, without a dialog.
- Remove Pause/Resume, F9, checkpoint UI and New run confirmation. Start/Next and Stop are the only input controls; prior custom key preferences migrate automatically.
- Changing target windows or an input error safely stops rather than pausing. New runs use Start row and never automatically resume partial rows.
- Regression tests cover repeated real F8 input on an isolated Windows target and the simplified controls.

## v0.2.1 — 2026-12-26

- Require explicit new-run confirmation after Stop/Completed; no blind replay via hotkey.
- Configurable inter-key and pre-row delay, built-in combination actions and bounded custom sequences.
- Cancellable per-page batch preview with selection and atomic Undo; empty/mismatched pages do not overwrite input.
- Recognize common accounting negative amount forms, equal numeric duplicates and exact decimal subtotals.
- Bind foreground target identity to window/process/thread; protect retained input when opening another document.
- Extend GUI and unit regression tests; add packaged EXE startup smoke test and opt-in isolated real Win32 SendInput/global hotkey probes to Windows CI. Use verified release-candidate commits to avoid redundant CI runs on promotion.

## v0.2.0 — 2026-12-26

- Double Enter row action with interruptible 200 ms delay.
- Append mode, explicit multi-page rectangle capture, confirmation and skipped-page reporting.
- Independent line-number gutter with active row highlight.
- Read-only numeric review: raw text, recognized amounts, subtotal and duplicate/blank/non-amount hints.
- Safe stopped checkpoint resumption only after user review, original text/config/target validation; uncertain partial injections are not resumed.
- Configurable global function keys and built-in/custom local presets; only nonsensitive preferences persist.
- Added automated tests for timing, checks, multi-page capture, and checkpoint behavior.

## v0.1.0 — 2026-12-26

Initial local PDF column extractor and nonblocking keyboard entry engine. Windows x64 portable folder with bundled interpreter, dependencies and synthetic statements.
