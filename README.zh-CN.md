# PDF Auto Input · 0.8.1

Windows 10/11 x64 本地离线 PDF 列框选 + 键盘逐行输入工具。无 OCR、无账户；PDF 与键盘录入完全本地，只有可关闭的更新检查/主动下载会连接 GitHub，不记录或上传 PDF 与财务文本。

[![Windows 主程序截图（合成 PDF 与提取金额）](docs/images/app-preview-v0.8.1.png)](docs/images/app-preview-v0.8.1.png)

## 直接使用（不需要安装 Python）

1. **推荐：[下载独立 EXE](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.8.1/PDF_Auto_Input_v0.8.1_Windows_x64.exe)，直接双击运行。** 无需安装 Python 或下载其他文件。
2. **备用方式：[下载便携 ZIP](https://github.com/TomTang701/PDF-Auto-Input/releases/download/v0.8.1/PDF_Auto_Input_v0.8.1_Windows_x64.zip)**，完整解压后双击 `dist\PDF_Auto_Input.exe`。仅此文件夹版需要保留相邻的 `python/` 和 `app/`。
3. 点击 Open PDF 打开自己的 PDF；也可使用 ZIP 中的 `samples\synthetic_statement.pdf` 测试。
4. 在第 1 页从金额列第一行上方到最后一行下方拖出矩形；右侧应出现 24 行，例如第一行 `$1,234.56`、最后一行 `$12.05`。先核对文本，必要时编辑。第二页空白，用于测试无文字层提示。
5. 直接打开记事本或执行 `run_test_window.bat`，聚焦一个测试输入框。
6. 设置 After each row、字符间隔、行间延迟、起始行等。默认先按两次 **F8** 确认启动；自动模式连续输入，手动模式启动后每次按 F8 输入下一行。也可按应用里的 Start，然后在倒计时期间切换目标窗口。
7. 默认 F8 开始/下一行，F10 终止（Hotkeys 可自定义）。无暂停或续输操作；默认每次新运行需双 F8，取消勾选恢复单 F8。切换目标窗口会终止。
8. 先用测试数据验证，之后才使用 Excel / Sage 50。输入本身可能改变目标应用中的数据，本工具不会自动保存或撤销其他应用中的输入。

## 界面与紧凑窗口

顶部工具栏精简，PDF 和待录入区的按钮会根据宽度调整排列。拖动左右分栏的分隔条可改变比例，关闭后记忆。换行方式、录入模式、开始、终止和进度直接可见；间隔与行范围区域独立滚动。「高级设置…」展开按键间隔、行首等待和原有数据清理选项，收起不会更改数值。

[![实际中文紧凑窗口](docs/images/v0.8.1/chinese-window.png)](docs/images/v0.8.1/chinese-window.png)

[![实际高级设置界面](docs/images/v0.8.1/advanced-settings.png)](docs/images/v0.8.1/advanced-settings.png)

右侧原文定位行用橙色边框区分；绿色、蓝色及橙色提示仍代表已发送、下一行/当前行和可能中断的行。保留原有录入逻辑，不会自动修改内容。高级设置即便收起，也会在底部显示已启用的空行/空格清理或关闭末行换行等非默认行为。

### 主题切换

顶部主题选择器支持默认（浅色）、深色、Windows XP 复古风格和 Windows 7 Aero 风格。即时切换，下次启动沿用；经典主题为现代 Windows 下的模拟配色，不代表支持旧系统。PDF 原始颜色及数据、框选、定位均保持不变；系统原生对话框遵循系统外观。

[![实际深色界面](docs/images/v0.8.1/theme-dark.png)](docs/images/v0.8.1/theme-dark.png)

<details>
<summary>Windows XP、Windows 7 主题和深色校对窗口</summary>

[![XP 主题](docs/images/v0.8.1/theme-xp.png)](docs/images/v0.8.1/theme-xp.png)

[![Windows 7 主题](docs/images/v0.8.1/theme-aero.png)](docs/images/v0.8.1/theme-aero.png)

[![深色校对](docs/images/v0.8.1/theme-dark-review.png)](docs/images/v0.8.1/theme-dark-review.png)

</details>

## 自动检查更新（可选）

若已使用 0.7.0 或 0.8.0，可在其「更新… → 立即检查」中直接更新到 0.8.1，不必手动下载。 从 0.7.0 起，启动时后台检查 GitHub 正式 Release，默认开启，不需登录或 API 密钥。发现新版本时，顶部「更新…」显示「有新版本」；仅在主程序空闲、前台且没有打开文档或输入时可能弹窗。随时点击「更新…」可主动检查、查看版本说明、跳过版本或取消启动检查。

[![实际更新窗口（合成版本数据演示）](docs/images/v0.8.1/software-update.png)](docs/images/v0.8.1/software-update.png)

- 独立 EXE 选择「立即更新」，确认后后台下载并校验大小与 SHA-256，完成后退出并由临时进程替换。新界面确认启动后才删除备份；失败尽量恢复旧 EXE。若文件被占用或没有写入权限，不绕过权限；保留旧文件或备份，必要时从发布页面手动下载。
- 便携文件夹版及源码只提供发布页链接，不强行替换文件。独立 EXE 更新保留现有文件名及非敏感设置，打开的 PDF 和未保存的文本不保留，请先复制/保存。
- 无网络或检查失败时软件照常使用，关闭开关后不自动联网。校验不是 Windows 代码签名，请只使用本官方 GitHub 仓库发布的文件。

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

## 核心功能图文教程

下列为真实 Windows 程序截图，仅使用合成测试数据。点击图片可查看原图，不会自动下载。

### 1. 精准框选与调整

1. 打开有文字层的 PDF。**自由框选**保留原来的拖拽操作；**两点智能框选**依次点击两个对角，移动鼠标预览，Esc 取消未完成的框选。
2. 智能模式按原始文字坐标和覆盖程度补全大部分已选中的完整数字、单词，同时排除仅擦到边缘的相邻文字。文字及左侧实际选中行号会高亮；请核对右侧结果。
3. 框选完成后，拖动 8 个边角手柄调整范围，拖动内部整体移动。松开即更新数据，右上角 × 关闭框但保留文字。滚动、缩放、翻页再返回时保持已确认坐标。
4. 调整只替换本次提取的内容，不重复追加。若手工修改后无法安全定位原内容，会提示确认且默认取消。可撤销恢复之前的编辑文本。

[主程序截图](docs/images/app-preview-v0.8.1.png)展示选中金额列、PDF 原文行号高亮及右侧提取值。两个行号栏均不可复制；源 PDF 行号包括表头。低倍率时自动省略相互重叠的行号但不重新编号，避免错误推断不规则的列。

### 2. 同一选区跨页批量提取

先框选一页上的目标列，再点击**批量应用选区…**，输入 `1-5,8` 等页码范围。预览逐页显示行数、状态和首末项；自动跳过页面尺寸不一致或无选区文字的页。核对布局后选择需要的有效页面并确认；取消不改变原有数据。勾选追加选区后保留原有值，撤销可恢复提交前文本。

[![批量提取逐页校对（真实 Windows 界面）](docs/images/v0.8.1/batch-preview.png)](docs/images/v0.8.1/batch-preview.png)

### 3. 定位 PDF 原文及查看录入进度

点击待输入文本框左侧的行号（位于右侧面板内），即可跳转到已知的 PDF 原始页，并用橙色边框高亮该行实际提取文字。自由框选、智能框选、模板与批量提取均支持。手动编辑、撤销、打开其他 PDF 后清除来源映射，不会猜测文字来自何处；原始内容不变。

[![在实际 Windows 界面定位 PDF 原文](docs/images/v0.8.1/source-location.png)](docs/images/v0.8.1/source-location.png)

点击**追加下一页**可显式复用当前已完成的矩形，在相同尺寸的下一页提取并追加；空白页或尺寸不符时不改变输入。同尺寸也可能布局不同，务必核对；多页仍可使用批量预览。

录入时蓝色为当前或下一行，绿色 ✓ 为已处理，橙色 ! 为中断时可能部分输入的行。标记只代表本程序的按键进度，不能保证 Sage 50/Excel 已接收。终止后核对目标，手动设置起始行再开始；编辑后清除旧进度。

### 4. 指定数据类型校对

打开**校对**，可以自动识别或指定日期、金额、文本；已知来源的行显示 PDF 页码。空行、重复值和无效格式仅提示，不修改任何内容，也不猜测漏掉的值。

[![真实 Windows 校对界面及类型选择](docs/images/v0.8.1/explicit-review.png)](docs/images/v0.8.1/explicit-review.png)

### 5. 自动填充数字

点击待输入框上方的**生成数字…**，输入起始值、递增值和行数（1–10000），点击生成并替换。示例 `1001 / 1 / 5` 生成 1001 到 1005，每行一个数字；支持负递增、小数和零步长，精确计算。生成会替换右侧文本，重置行范围及默认单回车，可撤销，不会自动开始输入。

[![数字序列生成参数](docs/images/v0.8.1/number-generator.png)](docs/images/v0.8.1/number-generator.png)

### 6. 自定义换行按键序列

在换行操作选**自定义**，打开**编辑序列…**，每点击一次添加后按一个键，最多 20 个标准键；支持上移、下移、删除、保存及按键间隔设置。示例 `Enter → Tab → Down`。不在后台监听键盘，拒绝组合键、系统键及开始/终止热键，小键盘按键检查 Num Lock。

[![自定义按键顺序及间隔](docs/images/v0.8.1/custom-sequence.png)](docs/images/v0.8.1/custom-sequence.png)

### 7. 双 F8 高效确认并录入

1. 点击其他软件的目标输入位置，按一次 **F8**。鼠标旁出现当前换行方式（如双回车），不抢焦点、不用点击。
2. 不移动鼠标，再按 **F8** 确认开始。鼠标移动、可检测的目标焦点变化、文本或设置变化、F10 均取消首次确认。运行中手动下一行只需一次 F8；**F10** 随时终止。
3. 日期自动双回车与双 F8 确认独立配置，默认开启；纯日期自动选择双回车，关闭双 F8 选项则一次 F8 开始。不占用 F7。

[![真实双 F8 确认提示，在合成测试窗口内显示](docs/images/v0.8.1/start-confirmation.png)](docs/images/v0.8.1/start-confirmation.png)

## 其他功能与注意事项

- **校对：** 只读查看金额小计、日期及文本类型、重复值、非金额等提示，不删除或改写原文。
- **模板：** 保存归一化选区、页面尺寸与非敏感输入设置；相同尺寸的 PDF 可显式应用并核对，尺寸不符会拒绝。
- **界面：** 中英文切换、缩放与独立滚动设置区，开始/终止及进度固定底部；关闭时记住语言、模式、快捷键、序列和延迟等设置，不保留 PDF 路径、文字、实际选区、行范围或待确认状态。
- **安全：** 中断后核对目标中的半行与起始行；不会自动恢复或重放。Windows 可能无法识别同一窗口内部活动单元格变化，因此必须先用测试数据验证实际 Sage 50 或 Excel 流程。

历史更新见 [CHANGELOG.md](CHANGELOG.md)，完整测试记录见 [测试报告](docs/TEST_REPORT.md)。

## 构建单文件 EXE（Windows）
便携文件夹已经带 Python，不要求系统安装 Python。若需要真正的 PyInstaller 单文件，请双击项目根目录 `build.bat`。首次构建需联网下载开发/打包依赖，PDF 处理仍离线。脚本使用项目内 Python（若无则使用已安装的 Python 3.12 x64），创建独立 .venv-win，不改 PATH 或系统设置。执行单元测试、PyInstaller、启动 smoke test，成功输出 `dist_single\PDF_Auto_Input.exe`。备用文件夹模式：命令行执行 `build.bat --onedir`，输出 `dist_onedir\PDF_Auto_Input\PDF_Auto_Input.exe`。原有 dist 便携版不被覆盖。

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
