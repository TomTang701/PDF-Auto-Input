# v0.2.2 repeat-run regression review

User feedback: the second run should use F8 directly, without F9 or a New run dialog. Only Start/Next and Stop are needed.

Linux local test: 58 cases, 53 passed, 5 Windows GUI/native checks explicitly skipped, no failures. See test-output-v0.2.2.txt. Removed pause and checkpoint continuation by request, not a hidden change: stopping, changing window, or detecting input failure terminates the run. New F8 is an intentional fresh run from the configured Start row. No auto-replay. Current source/selection review guard remains.

Windows CI verifies actual F8/F10 registration, ordinary F9 delivery, two consecutive real F8-triggered runs into synthetic Tk input, original PDF/batch/undo regression, and packaged EXE startup. Read the exact run and result in release notes. Real Sage 50 behavior still requires local acceptance.
