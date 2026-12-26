# v0.2.1 local regression review
2026-12-26. Linux Python 3.12.16. 51 tests, 47 passed, two GUI tests skipped because this environment has no display and two native Windows tests skipped (explicitly enabled in Windows CI only); zero failures. Exact logs: test-output-v0.2.1.txt.

New regression coverage:
- stopped/completed hotkey replay blocked without explicit restart;
- inter-action and before-row delays, custom-action order, pause/focus checks, final-row bypass;
- same HWND with different process identity pauses;
- common negative currency formats, exact numeric duplicate comparison, arbitrary-precision subtotal;
- per-page batch status, count and selection; profile settings round trip;
- GUI batch preview/apply/Undo and confirmed restart tests are exercised on the Windows runner when available.
- packaged EXE launch smoke step in Windows workflow.

Native Windows job outcomes and exact artifact hashes are attached to the GitHub release; user PC real Sage 50/Excel input still requires acceptance.

Native Windows CI probe launches a synthetic Tk target in a separate process, checks its exact foreground/process identity before injecting characters and keys, and tests real RegisterHotKey dispatch. If the runner lacks a usable foreground desktop or keys are unavailable, those cases are explicitly skipped. No live financial software or data is used.
