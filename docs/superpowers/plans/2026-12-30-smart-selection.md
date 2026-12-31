# Precise selection implementation plan

**Goal:** Add editable two-click smart rectangles without changing free selection.
**Architecture:** PDF glyph grouping and pure geometry/capture replacement helpers; Tk canvas events manage normalized state. Existing editor undo and preferences remain the source of truth.
**Spec:** docs/superpowers/specs/2026-12-30-smart-selection-design.md

- [ ] Test smart capture majority overlap, punctuation, adjacent column, rotated/cropped pages and blank page; implement shared row formatting and smart extraction.
- [ ] Test normalized resize/move, clamp, crossing, append-safe replacement, stale text and preference validation; implement pure helpers.
- [ ] Test real Tk two-click creation, live highlight, adjustment, close, normalized zoom, page return, Escape, undo, language and existing free drag; implement interaction and guards.
- [ ] Test source-row position calculation, zoom/scroll and dense-label suppression; add separate noninteractive PDF gutter.
- [ ] Verify full local suite, then Windows candidate CI, actual screenshot and packaged EXE. Update version/README/release, promote only tested commit, remove candidate branch.

Review focus: overlapping neighbors, blank or tiny selection, movement across page edges, manual edits and append, navigation/zoom during pending gesture, hotkey start while gesture pending.
