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
   - [ ] NumPad Down：先切 Num Lock OFF（应为小键盘 Down），若错误状态要暂停
   - [ ] NumPad 2：先切 Num Lock ON（应输入小键盘数字 2）；错误状态要暂停
   - [ ] Tab：下一个控件
   - [ ] None：相邻文本连续输入
4. [ ] 测试应用不是前台时 F8 能开始，F9 能暂停/继续，F10 能及时停止。将行间延迟设 5000ms，间隔中 Stop 仍应生效。
5. [ ] 手动模式下首次 F8 输入一行；等待并再次 F8 才输入下一行。
6. [ ] 输入过程中 Alt+Tab 到别的窗口；确认自动暂停且另一个窗口没有收到后续字符。回原窗口 F9 后继续，不重复已发送字符。F10 必须停止。若发现目标被部分输入，先检查并手工修正。
7. [ ] 起始行设 2，应跳过第一行；空行默认保留；勾选 Ignore blank rows 后跳过。Trim 默认关闭。取消 final row action，最后一行无额外按键。
8. [ ] 测试 Unicode：中、é、😀 及常见字符（目标软件可能不支持某些字符）。金额中货币符号、小数点、负号、括号、逗号不要被改动。
9. [ ] 在 Notepad / Excel 的临时空白工作表再次验证，之后才考虑 Sage 50。
10. [ ] 运行中关闭本工具；不应有残余输入或占用 F8/F9/F10；重新打开后快捷键正常。
11. [ ] F8 / F9 / F10 被其他软件占用时出现提示；若 F10 不可注册，Start 禁用。

## C. 可选单文件
- [ ] 双击 build.bat，待日志中测试和 PyInstaller 完成。
- [ ] 检查 dist_single\PDF_Auto_Input.exe 的 smoke test 结果，移动该单文件至另一目录。
- [ ] 在无 Python 的 Windows x64 环境双击启动，并重复 A/B。

## D. v0.2 additions
- [ ] Double Enter produces two Enter events separated by 200 ms; a Stop/Pause between events prevents further injection; final row setting suppresses both events.
- [ ] Append selections across pages maintains earlier text; batch applies the selected rectangle to explicit page ranges and reports skipped pages.
- [ ] Line numbers track scroll and active row but do not appear in Copy or typed text.
- [ ] Review displays recognized-value subtotal, repeated values, blank/non-amount rows without editing the text.
- [ ] Stop while typing, inspect original field, choose Resume stopped checkpoint, then refocus original target and press Pause/Resume. Changing data or settings prevents checkpoint resume.
- [ ] Choose three different function keys, test Start/Next, Pause/Resume and emergency Stop. Conflicting registration must not silently enable input.
- [ ] Save a custom preset; restart and apply it. No PDF content or entered text is saved.

## E. v0.2.1 additions
- [ ] Stop after partial row and press Start hotkey: no new typing. Confirm New run explicitly or resume eligible stopped checkpoint.
- [ ] Set custom key sequence, key gap and before-row delay; observe ordered events in the synthetic test window.
- [ ] Batch across mixed pages: verify preview rows, deselect unwanted pages, cancel without altering existing text, then apply and Undo.
- [ ] Open a different PDF without Append; previous editor text is retained but start is blocked until confirmed or replaced.
- [ ] Review negative currency formatting and numerically equal duplicate hints; copied text is unchanged.
- [ ] Test the packaged EXE on Windows before using genuine financial data.
