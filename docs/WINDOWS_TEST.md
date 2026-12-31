# Windows 10/11 实机验收清单（请用合成数据）

本文件列出尚待真实 Windows 验证的部分。不要用公司账簿进行初次测试。

## A. 便携版与界面
- [ ] 将整个项目解压到包含空格的普通文件路径，双击 dist\PDF_Auto_Input.exe，不安装 Python，不需要管理员权限。
- [ ] 拖放 samples\synthetic_statement.pdf；Open PDF 也可打开。
- [ ] 第1页金额列框选：24行，和 samples\expected_amounts.txt 完全相同。
- [ ] 在 75%、100%、150%、200% 下重复框选，滚动后再次测试；反向拖动也应成功。
- [ ] 第2页显示没有可选择文字；右侧不会自动产生数据。
- [ ] 测试上一页、下一页、输入页码、复制选区、文本编辑和清空、缩放窗口。Windows 显示缩放 100% / 150% 重新启动并重复测试。
- [ ] 截图或记录失败步骤，不要发包含真实敏感信息的 PDF。

## B. 键盘与控制
1. 使用 run_test_window.bat 启动本地合成格子测试窗口（事件日志只在内存中）。
2. 在应用右侧输入 A1 / -1,234.56 / 3.14（每项独占一行），设 200ms 字符间隔以便观察。
3. 分别设置以下操作，每次清空测试窗口、从第一格重新开始：
   - [ ] Enter：每一行后普通 Return
   - [ ] Down：独立向下方向键
   - [ ] 自定义捕获 NumPad Down：先切 Num Lock OFF（应为小键盘 Down），错误状态应终止
   - [ ] 自定义捕获 NumPad 2：先切 Num Lock ON（应输入小键盘数字 2）；错误状态应终止
   - [ ] Tab：下一个控件
   - [ ] None：相邻文本连续输入
4. [ ] 测试应用不是前台时 F8 能开始，F10 能及时停止；完成后直接再按 F8，无弹窗。将行间延迟设 5000ms，间隔中 Stop 仍应生效。
5. [ ] 手动模式下首次 F8 输入一行；等待并再次 F8 才输入下一行。
6. [ ] 输入过程中 Alt+Tab 到别的窗口；确认自动停止且另一个窗口没有收到后续字符。回原窗口检查起始行后 F8 开始新一轮。F10 必须停止。若发现目标被部分输入，先检查并手工修正。
7. [ ] 起始行设 2，应跳过第一行；空行默认保留；勾选 Ignore blank rows 后跳过。Trim 默认关闭。取消 final row action，最后一行无额外按键。
8. [ ] 测试 Unicode：中、é、😀 及常见字符（目标软件可能不支持某些字符）。金额中货币符号、小数点、负号、括号、逗号不要被改动。
9. [ ] 在 Notepad / Excel 的临时空白工作表再次验证，之后才考虑 Sage 50。
10. [ ] 运行中关闭本工具；不应有残余输入或占用 F8/F10；重新打开后快捷键正常。
11. [ ] F8 / F10 被其他软件占用时出现提示；若 F10 不可注册，Start 禁用。

## C. 可选单文件
- [ ] 双击 build.bat，待日志中测试和 PyInstaller 完成。
- [ ] 检查 dist_single\PDF_Auto_Input.exe 的 smoke test 结果，移动该单文件至另一目录。
- [ ] 在无 Python 的 Windows x64 环境双击启动，并重复 A/B。

## D. v0.2 additions
- [ ] Custom sequence editor Add waits for exactly one key and appends it; a second key without Add does not append; F8/F10 cannot be captured when registered. Move up, Move down, Remove and Save; settings reload on next launch; check F10 stops in a sequence.
- [ ] At 900×600 the settings area scrolls independently; verify the first and last options and fixed Start/Stop controls. Default countdown shows 1 second; exactly six actions are presented.
- [ ] Contextual review differentiates text, date and amount, and retains original data.
- [ ] Switch English / 简体中文 and back; all core setting labels change and original input, canonical key and range remain unchanged.
- [ ] Capture original rows 2–3 only; validate End row 0, invalid end, skipped blanks and final key.
- [ ] Save PDF template and apply to synthetic PDF; geometry mismatch retains prior data and does not start input.
- [ ] Date confirmation remains centered inside the application client area while moving/resizing/maximizing the main window or moving it between screens. Confirm keyboard traversal stays on its controls and Escape/close keeps Single Enter.
- [ ] Date-only selection offers Single Enter or Double Enter once; mixed/invalid rows do not trigger it. Uncheck Auto Double Enter for date rows to disable automatic switching and grey out confirmation; uncheck confirmation alone to switch automatically without a popup. Closing the dialog keeps Single Enter; verify F8 repeats without extra prompts.
- [ ] Double Enter produces two Enter events separated by 200 ms; a Stop between events prevents further injection; final row setting suppresses both events.
- [ ] Append selections across pages maintains earlier text; batch applies the selected rectangle to explicit page ranges and reports skipped pages.
- [ ] Line numbers track scroll and active row but do not appear in Copy or typed text.
- [ ] Review displays recognized-value subtotal, repeated values, blank/non-amount rows without editing the text.
- [ ] Stop while typing, inspect original field, choose the correct Start row, then focus target and press F8 for a new run.
- [ ] Choose two different function keys, test Start/Next and emergency Stop. Conflicting registration must not silently enable input.
- [ ] Save a custom sequence/template; restart and apply it. No PDF content or entered text is saved. Legacy presets are retained in preference storage but not shown.

## E. v0.2.1 additions
- [ ] Stop after partial row, confirm no more text is entered automatically. Press F8 explicitly to start a fresh run at the configured row.
- [ ] Set custom key sequence, key gap and before-row delay; observe ordered events in the synthetic test window.
- [ ] Batch across mixed pages: verify preview rows, deselect unwanted pages, cancel without altering existing text, then apply and Undo.
- [ ] Open a different PDF without Append; previous editor text is retained but start is blocked until confirmed or replaced.
- [ ] Review negative currency formatting and numerically equal duplicate hints; copied text is unchanged.
- [ ] Test the packaged EXE on Windows before using genuine financial data.

## F. v0.2.2 simplified controls
- [ ] Run a complete selection. Focus the next desired target cell; press F8 again. New run starts without any modal dialog.
- [ ] Ensure F9 behaves like a normal application key; the program only owns F8/F10 by default.
- [ ] Stop during input; verify no auto continuation and manually adjust Start row before the next F8.

## v0.3.2 数字填充
- [ ] 输入 1001 / 1 / 5，生成 5 行；核对行号、行范围、单回车及 F8 不自动启动。
- [ ] 输入 1.25 / -0.10 / 3，核对 1.25、1.15、1.05；零步长有效，非法行数不修改原文。
- [ ] 取消与撤销保留原文本；中文界面文字正确，缩小窗口后仍可用。

## v0.4.0 两次 F8 与配置保存
- [ ] 初次运行两项默认勾选。日期数据自动双回车，其他默认单回车。
- [ ] 在测试目标点选输入位置，F8 只显示提醒；移动鼠标再移回，F8 仍是首次。再按 F8 输入。
- [ ] F10 取消并核对未输入；关闭双 F8 后单次 F8；手动模式下一行不重复确认。
- [ ] 修改输入模式、延时、复选框、缩放后关闭重启，验证保持设置且文本框空白。
- [ ] Sage 50 使用测试数据验证实际单元格焦点，不能以合成控件结果替代。

## v0.5.0 两点智能选区
- 打开合成 PDF，切换两点智能框选，点击金额列两个角点；预览高亮应和右侧 24 行金额一致。
- 在 50%、100%、150% 缩放和滚动后重复，调整各边角和整体移动；检查负号、货币符号、千位分隔符、小数及相邻列。
- 追加模式下调整选区不得重复追加；手工改动后默认取消冲突调整。核对撤销、关闭选区保留文字、翻页恢复、Esc 取消、配置重启。
- 未完成选区时按开始快捷键不可向目标窗口输入。自由框选和原有键盘操作不变。

- 验证左侧源文档行号随 PDF 实际文字行、缩放和滚动对齐，空白页无行号，选中时高亮对应实际文字行，行号不进入复制或提取结果。

## v0.6.0 单列定位与录入标记

- 框选合成金额；点击右侧行号，确认 PDF 页码、对应文字橙色边框，缩放后仍准确。跨页追加后点击前后页的行号，验证跳页不改数据。手动编辑、Undo、新文件后不得定位猜测的原文。
- 在两页同布局测试 PDF 上点击追加下一页；确认新值追加、已有值不重复，末页/空页/尺寸不符不更改数据。
- 使用合成测试窗口，录入时核对蓝色下一行、绿色已处理、橙色中断提示。字符或串联按键中途终止后不得自动续输；在倒计时结束前终止不得将行标成已发送。
- Review 分别选择日期、金额、文本；验证提示和来源页码，原数据不变。

## v0.7.0 update acceptance (use a disposable EXE copy)
- Launch standalone; Updates shows current version. Check now succeeds or reports network error; disable startup check and restart to confirm it persists.
- When a newer stable release is available, test Later, Skip, manual check overriding Skip, and explicit Update now. Save/copy any input first; restart should retain language, hotkeys, delays and setting values. No PDF paths/text are persisted.
- Disconnect networking before checking; PDF extraction and input must continue normally. Try a read-only directory: no permission bypass or destructive replacement.
- Verify executable path remains unchanged and application title reflects new version. Real Sage 50 workflows still require separate acceptance.

## v0.8.0 layout acceptance
- Resize to 880×600, 1024×700, 1280×900; test English/Chinese, high-DPI Windows display and drag the divider. Row action, mode, Start, Stop and progress remain visible. Scroll settings independently; open/collapse Advanced without altering values.
- Enable ignore blank or trim or disable last-row action and check footer indicators while Advanced is collapsed; review before typing. Close/reopen to verify split and disclosure preferences. Ensure source-located row has an amber outline; existing run marks and selection behavior unchanged.
- Upgrade a disposable v0.7.0 standalone EXE through Updates → Check now. Check title v0.8.0 and retained preferences, then try a synthetic PDF. CI tested previous helper with new candidate; production machine acceptance remains local.

## v0.8.1 theme and update acceptance

- Switch all four visual themes on the same open synthetic PDF. Verify the editor, selection, source row, input settings and scroll positions remain intact. Close/reopen to verify persisted theme.
- Confirm theme switching in both UI languages, compact window, and dark review/update dialogs. PDF graphics remain original.
- On a disposable copy of the v0.8.0 standalone EXE, select Updates → Check now → Update now. Verify checksum, existing filename, title v0.8.1, retained settings and successful startup. Do not use production financial data.

## v0.8.2 guide and localized update notes

- Open User guide from the top bar; navigate every chapter in English and Simplified Chinese. Pictures must show the corresponding real UI language and use synthetic example data. Verify scrolling and resizing, dark theme readability and that closing guide leaves the PDF and input unchanged.
- Check a release with publisher-maintained English/Chinese note blocks. The dialog displays only the active language, falling back clearly to original notes when that language is unavailable.
- Upgrade an isolated v0.8.1 standalone EXE. Verify the new guide works without any additional files and previous dark theme and preferences are retained.

## v0.9.0 precision selection and PDF search

- At 50–100% zoom, drag or start a two-point selection; verify the magnifier is offset from the pointer, follows the exact point and disappears when complete/cancelled. Check manual Alt above 100%, Auto loupe opt-out, viewport edges, scrolled/rotated pages and unaltered extraction coordinates.
- Find a keyword across pages: current result highlighted independently; next/previous navigation, no-result state, close/cancellation and opening another PDF. Existing extracted data remains unchanged. Verify empty image-only pages are not OCR-processed.
- Open guide as a normal desktop window: minimize, restore, maximize and close; verify current language, screenshots and original input are preserved.

## v0.9.1 pre-release gate

- Real disposable Windows mouse/Alt input: turn Auto loupe off, physically drag the mouse and check no overlay. Hold Alt and move between distinct pointer coordinates; verify crosshair sample changes and release hides it. Check real two-point selection and both click stages.
- Exercise free rectangle and two-point modes at 50%, 100% and 125%, with the auto option on and off; other modifier masks must not trigger a manual overlay. Confirm Escape and completing a gesture clear overlay and settings survive restart.
- Find repeated text across pages, navigate forward/back, search an absent string, cancel a pending search, replace the PDF while searching, confirm unchanged editor and no saved query.
- Upgrade an isolated published v0.9.0 EXE using its actual helper. Verify checksum, target path, GUI-ready ACK, cleanup, actual localized new-features dialog, retained preferences and one-time marker. Close/relaunch normally and confirm the notice does not repeat.
- No release on failed gate. Use real native CI for physical pointer/input checks; never inject events into a user's live financial data. Local tests and statically checked folder distribution supplement the Windows-native suite.

## v0.9.2 text-spacing regression
- [ ] In the synthetic statement at 175%, select only descriptions 10–13 and verify 11 remains 11 (not 1 1); repeat with dates included, and in both free and smart selection.
- [ ] Check explicit spaces, repeated narrow characters, neighboring columns, and the bilingual Alt hint at compact window sizes.

## v0.9.3 focus and edge review
- [ ] At 125–175% intentionally cut the first character of a synthetic description. Confirm the amber edge advisory appears without changing the extracted text; expand the rectangle and verify the warning clears.
- [ ] Repeat in both languages and smart mode; intentionally snapped whole tokens should not warn. Review flagged batch pages before applying.
- [ ] In a synthetic multi-field target, change to another editable control inside the same window during text entry; verify immediate stop and uncertain-row mark. Confirm deliberate Tab/Enter navigation and manual next-row still work.
- [ ] Cancel a pending two-press confirmation; confirm the status no longer asks for a second start.
