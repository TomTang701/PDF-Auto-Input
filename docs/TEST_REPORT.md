# PDF Auto Input — 测试报告

## v0.9.6
- Local Linux: 200 tests, 164 passed, 36 native/GUI skipped; both static portable checks passed. Whole-batch date validation rejects mixed/invalid rows and leap dates invalid for the chosen year; preferences persist the opt-in flag, year and placement.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/53195451003): 200 tests, 198 passed, two portable-only checks skipped (passed locally). Real GUI verified configuration-only save, checkbox association/off switch, free and smart captures, adjustment, raw PDF selection and source mapping, two-step undo, whole/partial/mixed paste, ordinary editing and date detection. All prior native and PDF regressions passed.
- Actual published v0.9.5 EXE verified against SHA-256 and upgraded in both languages. One-time localized notice, settings, staging cleanup, normal relaunch, standalone launch and bundled guide verified. All 47 real synthetic-data screenshots verified. Actual Sage 50 acceptance and native folder-portable launch remain unverified.

## v0.9.5
- Local Linux: 196 tests, 161 passed, 35 native/GUI skipped. Both portable static checks passed. Date-year completion validates custom years and leap dates, both year orders, output widths and line endings, preserving other rows.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/53193481829): 196 tests, 194 passed, two portable-only checks skipped (passed locally). Real editor date dialog verified default year, invalid year lockout, both year positions, example and count, manual cancel, Undo, selected input range and automatic Double Enter. Native Windows mouse/Alt checks, both selection modes, all zoom levels through 300%, scrolled PDF and opt-out passed.
- Actual published v0.9.4 EXE verified against SHA-256 and upgraded in both languages. One-time new-features notice, configuration preservation, staging cleanup, normal relaunch, standalone launch and both offline guide languages passed. All 45 real synthetic-data screenshots verified. Actual Sage 50 acceptance and native folder-portable launch remain unverified.

## v0.9.4
- Local Linux: 187 tests, 153 passed, 34 native/GUI skipped; portable x64 launcher, bundled source and guide asset static checks passed.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/53129783427): 187 tests, 185 passed, two portable-only checks skipped (passed locally). Search cap boundary, unreadable-page warnings, language switching, custom start key and real-window search tests passed. All existing native input and PDF regression tests passed.
- Actual published v0.9.3 EXE verified against SHA-256 and upgraded twice, retaining settings and dark theme. Both English and Chinese one-time notices, startup acknowledgement, staging cleanup and ordinary relaunch verified. Packaged launch and bilingual offline guide smoke tests passed.
- Refreshed real Windows synthetic-data screenshots; sample update illustration always shows a strictly newer version. Folder-portable launcher verified statically; real Sage 50 acceptance remains unverified.

## v0.9.3
- Local Linux: 179 tests, 146 passed, 33 native/GUI skipped. Both static portable checks passed. Real PDF matrix covers five font styles, five font sizes, two selection modes, repeated narrow characters and financial strings; boundary warnings preserve extraction.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52936572865): 179 tests, 177 passed, two portable-only skipped (passed locally). Actual native Win32 EDIT controls verified same-window child focus changes stop a partly typed row; deliberate navigation and manual next-row behavior preserved. GUI verified amber boundary advisory, language switch, zoom and scroll reuse, and clear cancelled-confirmation status. Existing native input, layout, magnifier and search regressions passed.
- Synthetic local benchmark: 20 pages with 100 rows each, no-match search 2.204 s → 0.042 s. 100,000 source-row positions / 150 scroll offsets: 3.446 s full scans → 0.0112 s indexed lookups after one precomputation, with identical labels. These are controlled algorithm benchmarks, not guarantees of end-to-end or real-world performance.
- Actual published v0.9.2 helper verified by SHA-256 and exercised in Chinese and English. Standalone replacement, startup, one-time localized notice, preferences, staging cleanup and ordinary relaunch verified. Actual Windows screenshots and all 22 bundled guide images verified. Real Sage 50 acceptance remains unverified.

## v0.9.2
- Local Linux: 165 tests, 134 passed, 31 Windows/GUI skipped. Both portable static checks passed. Additional PDFium probe covered 5 font styles × 5 sizes × 2 modes.
- [Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52930286679): 165 tests, 163 passed, 2 portable-only skipped (passed locally). Regression reproduces the user-reported single-column 11 → 1 1 error, both selection modes at 175% in actual GUI, adjacent columns and genuine spaces, zoom/scroll independence and the bilingual Alt hint. Existing native input, layout, search and magnifier regressions passed.
- Actual published v0.9.1 standalone helper verified by SHA-256 and exercised in Chinese and English; replacement, startup, localized one-time notice, persisted settings, normal relaunch and staging cleanup passed. Real Windows guide assets, PyInstaller build, EXE launch and bundled guide smoke test passed. User-specific Sage 50 acceptance remains unverified.

## v0.9.1
- Linux: 161 tests, 131 passed, 30 native/GUI skipped. Both portable-only PE/bootstrap, exact source and guide asset tests passed.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52927767337): 161 tests, 159 passed and 2 portable-only skipped (locally passed). Additional release gate checks used physical Windows mouse dragging, actual checkbox clicks, Alt key down/up, real pointer movement at 50/75/100/150% and switched NumLock states; repeated sequences verified opt-out, following and cleanup. Both selection modes, query cancellation, cross-page navigation and settings persisted. No real user data or foreground target used.
- Actual published v0.9.0 helper verified against SHA-256 and exercised twice with both locale preferences. Both real new EXEs displayed the corresponding post-update notice, retained settings/dark theme and cleaned stage; both normal relaunches did not repeat the notice. Native keyboard, GUI, build, launch and all 22 bundled help illustrations verified.
- CI pip dependency cache restored on second verification; docs-only PR changes are excluded and superseded candidate runs cancelled. Old v0.9.0 superseded, not overwritten.

## v0.9.0
- Local Linux: 155 tests, 129 passed, 26 native/GUI skipped; portable PE/bootstrap, source and all bundled guide asset checks passed.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52925402101): 155 tests, 153 passed, 2 portable-only skipped (passed locally). Verified case-insensitive native PDF search, independent page access and visual match order across multiple pages; actual search highlight/navigation, no input/selection changes, automatic and high-zoom Alt magnifier, pointer containment and cleanup, plus native resizable/minimizable/maximizable guide. Reviewed screenshots in both languages and improved overlay edge clearance and guide sizing.
- All 22 language-matched guide illustrations were generated using actual Windows synthetic-data GUI, bundled and checked in the standalone application. Native keyboard regression, EXE build and launch, actual published v0.8.2 updater transaction, dark theme and preference retention and staging cleanup passed. No live financial data used; actual Sage 50 acceptance remains user-side.

## v0.8.2
- Local Linux: 149 tests, 124 passed, 25 native/GUI skipped; portable PE/bootstrap, exact bundled guide assets and source consistency passed.
- [Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52922125758): 149 tests, 147 passed and 2 portable-only skipped (passed locally). Verified nine localized chapters, navigation without altering input, plain-text bilingual release-note selection and original-note fallback. Captured all 18 real English/Chinese guide screenshots and verified the guide inside the actual standalone executable, both locales and all nine chapters. 17 actual Windows documentation screenshots including the two language-matched reader views. No OCR or network dependency for reading.
- Verified actual published v0.8.1 helper against its SHA-256 and performed replacement with new GUI-ready acknowledgement, prior settings (including dark theme) retained and staging directory removed. Native keyboard tests, packaged EXE launch and existing safety regression passed. Real Sage 50 use remains user-side acceptance.

## v0.8.1
- Local Linux: 146 tests, 122 passed, 24 native/GUI skipped; portable PE/bootstrap and source consistency passed.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52920449942): 146 tests, 144 passed, 2 portable-only skipped (passed locally). Verified four themes across an existing PDF and captured rows, preference persistence, language switch preserving page count, dark dialog colors, existing GUI/native keyboard regression, PyInstaller build and smoke startup. Fifteen actual Windows screenshots with synthetic data; reviewed visual layout and readability.
- Actual published 0.8.0 standalone helper was downloaded and checked against the prior release SHA-256; it replaced an isolated original EXE with the new candidate, verified the new executable digest and GUI-ready acknowledgement, waited for staging cleanup, and confirmed language, hotkeys, timing values, split, advanced and update preferences retained on close. Regression checks also cover tampered download and invalid executable rollback. Real user-side Sage 50 and in-place update acceptance remain unverified.

## v0.8.0
- Local Linux: 143 tests, 120 passed, 23 native/desktop skipped, zero failures; portable PE/bootstrap and source consistency passed.
- [Final Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52915697275): 143 tests, 141 passed and 2 portable-only skipped (local passed). GUI checks at 880×600, 1024×700, 1280×900, both languages and simulated larger Tk scaling. Verified fixed controls, independent settings scroll, advanced values surviving collapse, status summaries, split preference, source highlight and unchanged input text. Compact input row visibility regression tested; actual screenshots reviewed after two refinements.
- Actual published v0.7.0 standalone helper (downloaded and verified against SHA-256) successfully replaced the isolated target with the v0.8.0 candidate; the new GUI acknowledged readiness. Native keyboard tests, full regression, single-EXE packaging and smoke launch passed. Eleven actual Windows screenshots from synthetic input; folder ZIP verified statically. Real Sage 50 acceptance remains user-side.

## v0.7.0
- Local Linux: 138 tests, 117 passed, 21 skipped (desktop or native Windows required), zero failures. Includes verified reusable portable runtime PE/bootstrap and exact bundled source checks. Public stable-release API response verified against actual v0.6.0 asset metadata, including SHA-256.
- [Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52913214089): 138 tests, 136 passed, 2 portable-only skipped (passed locally); regression, actual GUI, native keyboard checks, EXE build and startup passed. Actual packaged onefile updater replaced an isolated target and the replacement GUI acknowledged readiness. Windows rollback test used an invalid executable; original file restored. Eight actual application screenshots; update dialog uses synthetic release metadata.
- Install was tested in an isolated Windows CI directory, not a production financial environment. Future real release-to-release download and acceptance on the user's Windows device remain to be checked. Folder ZIP was checked statically, not launched natively. The EXE is unsigned; integrity checking is not publisher signing. No auto-update without user approval.

## v0.6.0
- 本地 Linux：129 项检查，110 通过、19 个需要 GUI/Windows 环境的检查明确跳过。包含两个便携包静态检查。没有失败。
- [Windows CI](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52910721797)：129 项，127 通过、2 个便携包专用检查跳过（本地已通过）。实际 Windows GUI 验证跨页定位、手工编辑后清除映射、下一页追加及空白页保护；其余回归测试包含原生热键与键盘输入。PyInstaller 独立 EXE 构建和打包后启动 smoke test 通过。真实 Windows 界面共七张截图，使用合成数据。
- 原文映射仅在会话内，手工编辑、撤销及新文件后保守清除。录入进度只代表状态机处理的按键，不是业务软件确认。Sage 50 实际业务流程仍需用户实机验收。

## v0.5.0
- Local Linux: 119 tests, 103 passed, 16 skipped (desktop and Windows-native checks unavailable); no failures. Portable folder static PE/bootstrap and source consistency checks passed. Smart extraction tests cover full financial tokens, adjacent columns, explicit spaces, rotation, blank pages, batch capture, adjustable geometry, append protection, preferences and source row label alignment and selected-row highlighting.
- [Windows CI #26](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52904719747): 119 tests, 117 passed and 2 portable-only checks skipped (passed locally). PyInstaller single-file build and packaged launch passed. Windows CI tested interactive two-point selection, preview, resize, scrolling, row labels, manual-edit conflict, undo, page restoration, native hotkeys and packaged EXE startup. Actual Windows GUI screenshot was captured from the bundled synthetic PDF. The lightweight [documentation screenshot workflow](https://github.com/TomTang701/PDF-Auto-Input/actions/runs/52906113425) also captured the real number generator, custom sequence, batch preview, and non-activating F8 reminder in a synthetic native target. Real Sage 50 workflows still require user acceptance.

## v0.4.0
- Headless checks verify the two-press confirmation state machine, cursor/setting reset, exact initial focus guard and configuration allowlist/migration. Native Windows CI exercises actual F8 and F10, cursor movement, mode label preview and real text injection; separate GUI restart test verifies saved settings. See matching CI results for actual pass counts.

## v0.3.2
- 本地 Linux：97 项测试，87 通过、10 跳过（无桌面 GUI 与 Windows 原生输入），零失败；数字序列测试覆盖整数、小数、负步长、零步长、精确大整数、行数边界及非法参数。Windows CI 负责新增 GUI 测试、真实键盘回归、打包与启动。最终 Windows 结果见对应发行页的 CI。

## v0.3.1
- 本地 Linux：91 项测试，82 通过、9 跳过（4 GUI、5 Windows 原生输入）。Windows CI 验证单次按键捕获、六项操作、小窗口滚动、默认倒计时及分类校对；最终结果与真实合成数据截图见相应发行页。

## v0.3.0
- 本地 Linux：83 项测试，75 通过、8 跳过（4 GUI、4 Windows 原生输入）；Windows CI 进行真实 GUI、原生热键、模拟输入、打包和 EXE 启动。最终结果以发布页对应 CI 为准。
- 真实 Sage 50 / Excel 工作流程仍需用户验收；只使用合成测试数据。

## v0.2.3（2026-12-26）
- 本地 Linux 测试：72 项，66 通过、6 跳过（3 GUI、3 Windows 原生键盘输入）。
- 日期测试覆盖合法日期、无效日历日期、金额/混合行、空行、选择 Single/Double Enter、手动调整、双层复选框与无弹窗自动切换、清空新批次和重复提示防护。
- Windows GUI 实际弹窗按钮、复选框、真实 SendInput、全局热键和单文件 EXE 启动由 Windows CI 验证；请查看对应发行版和 Actions 结果。真实 Sage 50/Excel 场景仍需用户实机验收。

## 历史 v0.1
2026-12-26，Linux x86_64 云开发环境，Python 3.12.16。

## 已通过
- 25 项 unittest，其中 24 项 PASS、1 项因没有图形桌面明确 SKIP、0 项失败；详细结果见 test-output.txt。
- PDF 实测：三列 24 行，单独提取金额，与合成值逐行一致；不同缩放和模拟滚动坐标一致；反选、页旋转 90°（文字在最终视觉页面横向）、CropBox、无文字页、同一行内空格合并均通过。
- 纯状态机：精确输入顺序、自动/手动、空白行和起始行、暂停/恢复、停止倒计时和延迟、模拟前台窗口改变、拒绝重复启动及故障暂停/部分输入停止。
- Win32 **编码逻辑**：普通 Down 的 extended scan code、NumPad 区分及 Num Lock 检查、Tab/Enter、UTF-16 补充字符代理对。以上是单元测试，不代表 Windows 真实输入已验证。
- 静态便携包：Windows x64 原生 PE 启动器及 ZIP bootstrap，Python 3.12.16 x64、Tcl/Tk、Pillow、PDFium、TkDND Windows DLL 均已检查；关键 PE 导入表检查，要求的非系统 DLL 已包含。源文件与 dist/app 逐字节相同。Python 上游 release SHA-256 和全部4个依赖 wheel 的官方 PyPI SHA-256 均匹配。
- EXE 路径：dist/PDF_Auto_Input.exe（文件夹便携，不是独立单文件；必须保留 dist/python 和 dist/app）。

## 尚未验证
- 云机没有可用 Windows 10/11 桌面，也无法启动本地隔离 Xorg 显示，GUI smoke test 明确跳过。原生 Windows 文件拖放、GUI 缩放与滚动、DPI、真实 SendInput、Num Lock 状态、全局 F8/F9/F10、Excel/Sage 兼容、无 Python 的 Windows EXE 实际启动：全部待 Windows 实机验证。
- PyInstaller 单文件打包只能在 Windows 原生环境完成；build.bat 已提供，未声称单文件已构建或 smoke test 通过。
- 使用 docs/WINDOWS_TEST.md 验收；先使用合成 PDF 和本地测试窗口。
