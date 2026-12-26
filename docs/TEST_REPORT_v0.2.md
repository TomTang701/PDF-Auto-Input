# v0.2 verification

Linux x86_64 development environment, Dec 26 2026. 38 unittest cases: 37 PASS, 1 SKIP (GUI desktop unavailable), zero failures. See test-output-v0.2.txt.

Additional automated coverage: Double Enter spacing, pause/focus and stop between key events, manual mode/final-row bypass; safe resume and changed text/config refusal; batch region on repeated page sizes, skipped blank/different-sized pages; append, range validation, read-only amount subtotal and duplicate highlighting; hotkey validation, preferences round-trip, and portable bundle integrity.

Actual Windows desktop launch, native hotkey registration, SendInput, scrolling/line-number visuals, Excel/Sage compatibility remain to be verified on Windows. Only synthetic documents included. The folder-portable runtime is reused from verified upstream Windows artifacts.
