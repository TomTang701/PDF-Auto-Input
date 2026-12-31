# PDF Auto Input · 0.4.0

Windows 10/11 x64 本地离线 PDF 列框选 + 键盘逐行输入工具。无 OCR、无账户、无网络请求，不记录 PDF 或财务文本。

![Windows 主程序截图（合成 PDF 与提取金额）](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.4.0/PDF_Auto_Input_preview.png)

## 直接使用（不需要安装 Python）

1. **推荐：[下载独立 EXE](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.4.0/PDF_Auto_Input_v0.4.0_Windows_x64.exe)，直接双击运行。** 无需安装 Python 或下载其他文件。
2. **备用方式：[下载便携 ZIP](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.4.0/PDF_Auto_Input_v0.4.0_Windows_x64.zip)**，完整解压后双击 `dist\PDF_Auto_Input.exe`。仅此文件夹版需要保留相邻的 `python/` 和 `app/`。
3. 点击 Open PDF 打开自己的 PDF；也可使用 ZIP 中的 `samples\synthetic_statement.pdf` 测试。
4. 在第 1 页从金额列第一行上方到最后一行下方拖出矩形；右侧应出现 24 行，例如第一行 `$1,234.56`、最后一行 `$12.05`。先核对文本，必要时编辑。第二页空白，用于测试无文字层提示。
5. 直接打开记事本或执行 `run_test_window.bat`，聚焦一个测试输入框。
6. 设置 After each row、字符间隔、行间延迟、起始行等。默认先按两次 **F8** 确认启动；自动模式连续输入，手动模式启动后每次按 F8 输入下一行。也可按应用里的 Start，然后在倒计时期间切换目标窗口。
7. 默认 F8 开始/下一行，F10 终止（Hotkeys 可自定义）。无暂停或续输操作；默认每次新运行需双 F8，取消勾选恢复单 F8。切换目标窗口会终止。
8. 先用测试数据验证，之后才使用 Excel / Sage 50。输入本身可能改变目标应用中的数据，本工具不会自动保存或撤销其他应用中的输入。

### 按键与参数

| 设置 | 行为 |
|--|--|
| Enter | 普通回车（默认 Single Enter） |
| Auto Double Enter for date rows | 默认勾选，全日期自动双回车，非日期默认单回车。与双 F8 独立。 |
| Confirm start with two hotkey presses | 默认勾选，第一次 F8 只显示当前换行方式，第二次 F8 确认启动。移动鼠标、目标焦点或文本/设置变化、F10 都清除确认。取消勾选恢复一次 F8。不需要点击提示。 |
| Double Enter | 两次普通回车，间隔可设（默认 200ms），适用于先创建记录再进入下一行编辑的流程 |
| Down | 独立方向键（extended scan code） |
| Tab | 普通 Tab |
| Custom | 点击添加后按一个键，每次追加一个；可上移、下移、删除及保存 |
| None | 每行之间不发送额外键；适合自定义目标应用 |
| Character delay | 0–1000ms，默认 30ms |
| Row delay | 0–5000ms，默认 200ms |
| Countdown | 0–10s，默认 1s |
| Start row | 从原始编辑器的第几行开始（1-based），默认 1 |
| End row (0=all) | 原始行号（包含该行），0 表示全部；重新框选替换或清空重置范围 |
| Apply row action after final row | 默认勾选；取消则最后一行只输入文字 |

默认保留所有行和空格；可选择忽略空行或去除首尾空格。Unicode 用 SendInput 的 Unicode keyboard events 注入，不通过剪贴板粘贴；Copy 按钮只用于用户主动复制。Num Lock 状态不符时会终止，调整后核对起始行再按 F8。保持目标窗口和输入焦点不变；同一个窗口内切换活动单元格/控件并不一定会被检测。按 Stop 后检查目标中是否已输入半行。下次 F8 按当前 Start row 重新输入，不会自动续接半行。先检查目标，按需要设置起始行。0ms 表示不添加人为延时，依然有短事件循环开销。

识别日期只用于建议换行键，支持常见年月日、月/日/年、月/日、英文月份与中文日期；严格检查日历有效性。数据原样保留。新框选或编辑后重新计算日期类型。每次新运行按双 F8 确认；手动模式运行中的下一行仅需一次 F8。

## v0.4.0 焦点安全提醒与配置保存
- 鼠标旁显示当前换行方式，以第二次 F8 确认，不抢焦点、不需要点击。不占用 F7。
- 鼠标移动、可检测的焦点变化、内容或设置变化、F10 取消首次确认。
- 双 F8 和日期自动双回车两项独立，首次安装默认开启。
- 重启保留语言、快捷键、自定义序列、输入模式、延时、缩放、复选框等本地设置；不保存输入文本、PDF 路径、选区、行范围或确认状态。开启日期识别时新数据会重新判定回车；关闭时保留手动选定的回车方式。
- 同一控件内部的活动单元格可能无法通过 Windows 判断，实际 Sage 50 仍须先用测试数据验收。

## v0.3.2 数字自动填充
- 点击待输入框上方的“生成数字…”，输入起始值、递增值和行数（1–10000），点击“生成并替换”。例如 1001、1、5 将生成 1001 到 1005，每行一个数字。支持负数、小数、零步长，精确计算。
- 生成内容替换右侧文本，可撤销，重置行范围及默认单回车；不会自动输出，核对后按 F8。

## v0.3.1 易用性优化
- 换行仅显示单回车、双回车、Tab、向下、自定义、无操作。
- 自定义窗口每点一次“添加”，只捕获随后一个标准键盘按键，立即追加；不在后台监听。不能录入组合键、系统键或当前开始/终止快捷键；小键盘按键检查 Num Lock。
- 小窗口下设置区可独立滚动，开始/终止按钮与进度固定在底部，不依赖最大化。PDF 保留独立缩放及滚动。
- 校对按日期、金额、普通文本分别提供提示，只读且不修改原始文本；金额仍有合计。
- 默认倒计时 1 秒，仍可手动调整。

## v0.3 新功能
- Custom → Edit sequence：逐个添加支持的按键（最多 20 个），可上移、下移、删除和保存。Key gap 与自定义序列一并保存；输入期间仍可 F10 终止。
- English / 简体中文：右上角即时切换，记住界面语言，不改变原始文本或按键配置。
- Start row / End row：按原始行号指定包含两端的输入范围，End row 为 0 时输入到最后一行。
- Templates：保存选区、页面尺寸、按键与非敏感设置，可在同尺寸 PDF 中显式应用并校对；不保存路径、文件名或财务内容。
- 日期提示内嵌于主窗口中心；移动或调整窗口大小时跟随。多列对齐留待后续版本，默认单列流程保持简单。

## v0.2 新功能
- Append selections：勾选后每次框选将结果追加到待输入文本，默认仍为替换；不会混入显示行号。
- Apply selection to pages：将当前选区应用到指定页码，例如 2-10,15；自动跳过不同页面尺寸及无选区文字的页。提交前确认行数；仍需检查布局一致性。
- Review：只读逐行预览、识别金额小计、重复值和非金额/空行提醒；不删除重复行或改写数据。
- 左侧独立滚动行号栏，当前输入行高亮，行号不进入剪贴板和模拟输入。
- 双回车默认间隔 200ms，Key gap 可调整，Before row 可设行首等待；复杂组合通过自定义 1–20 个键串联。切窗和停止可在按键之间中断。
- Hotkeys：可选不同 F1–F11 热键（F12 为 Windows 保留）；无法注册 Stop 时禁用输入。
- v0.3.1 移除普通预设入口，保留旧配置兼容；使用自定义序列和选区模板。仅保存非敏感设置，不保留 PDF 或输入文字。
- 仅保留 F8 开始 / 下一行与 F10 终止；完成或停止后直接按 F8 开始新一轮。切换目标窗口则安全终止，不会自动恢复；先核对目标位置与 Start row。
- 批量框选逐页预览，选择要保留的页面；可以取消且不影响原有数据，确认后 Undo 可撤销。
- 金额审核支持常见负数格式并提示等值重复；仍保留原始文本。

## 构建单文件 EXE（Windows）
便携文件夹已经带 Python，不要求系统安装 Python。若需要真正的 PyInstaller 单文件，请双击项目根目录 `build.bat`。首次构建需联网下载开发/打包依赖，程序运行仍离线。脚本使用项目内 Python（若无则使用已安装的 Python 3.12 x64），创建独立 .venv-win，不改 PATH 或系统设置。执行单元测试、PyInstaller、启动 smoke test，成功输出 `dist_single\PDF_Auto_Input.exe`。备用文件夹模式：命令行执行 `build.bat --onedir`，输出 `dist_onedir\PDF_Auto_Input\PDF_Auto_Input.exe`。原有 dist 便携版不被覆盖。

## 源码运行与维护
Python 3.12 x64 + Tk（Windows Python 自带）。从项目根目录：
```bat
py -3.12-64 -m venv .venv-win
.venv-win\Scripts\python -m pip install -r requirements-dev.txt
.venv-win\Scripts\python -m unittest discover -v
.venv-win\Scripts\python app.py
```
`app.py` 界面；`pdf_extract.py` PDFium 坐标与字符提取；`input_engine.py` 单状态机（无阻塞 sleep）；`win_input.py` SendInput / RegisterHotKey；`tests/` 自动测试及测试窗口；`scripts/make_portable.py` 便携打包过程；`THIRD_PARTY_NOTICES.md` 开源说明；`docs/WINDOWS_TEST.md` 实机验收；`docs/TEST_REPORT.md` 当前测试证据。

## 已知限制
- 这是 Demo，不保证所有非标准 PDF 的字形/顺序都完全正确。按显示字符中心筛选，轴对齐矩形适合常见水平表格；旋转后的正常横向表格已做自动测试。无可用文字层时不会使用 OCR。复杂竖排、重叠字符、自定义字体编码或跨行排版需要人工核对。
- PDF 空白行没有字形，不会凭空重建；用户手动粘贴/编辑的空白行默认保留。
- 密码保护 PDF 若无法打开会提示，Demo 不提供密码输入。
- SendInput 受 Windows UIPI 权限限制及目标软件对 Unicode keyboard events 的支持影响。禁止绕过权限。若目标为管理员权限应用，不默认提权；可检查目标的正常运行方式。首次先在记事本、Excel 或测试窗口验证。
- 便携 EXE 已在 Linux 离线组装并做 PE 架构、DLL 文件、启动脚本 ZIP、原始包完整性静态核验。Linux 环境的 GUI 测试跳过；Windows CI 构建、GUI 和单文件启动状态以 GitHub Actions 与对应版本发布说明为准。真实按键和 Sage 50 仍需本机验收。未代码签名，Windows 可能提示未知发布者；不要关闭防护，先核对来源及哈希。
