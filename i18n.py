"""UI message catalog. Canonical setting IDs and user text are never translated."""
import re

ZH={
"Append next page":"追加下一页","Select a committed rectangle first":"请先完成框选",
"Already at the last PDF page":"已是 PDF 最后一页",
"Next page already has a smart selection; review it first":"下一页已有智能选区；请先核对",
"No verified PDF source for this row":"此行没有可核实的 PDF 来源",
"Click a row number to locate PDF source":"点击右侧行号定位 PDF 原文",
"✓ Keys sent   •   Blue: next   •   ! Check partial row":"✓ 按键已发送  •  蓝色：下一行  •  ! 检查中断行",
"Review type":"校对类型","Auto":"自动识别","Dates":"日期","Amounts":"金额","Text":"文本","PDF page":"PDF 页码",

"Selection mode":"选区模式","Free rectangle":"自由框选","Two-point smart":"两点智能框选",
"Click two corners to select":"点击两个角点框选","Click the second corner (Esc to cancel)":"点击第二个角点（Esc 取消）",
"Drag handles to adjust; × closes selection":"拖动手柄调整；× 关闭选区","Selection adjustment cancelled":"已取消选区调整",
"Selection closed; extracted text retained":"选区已关闭；保留提取文本",
"Input changed since this selection. Replace all input with the adjusted selection?":"本次提取后的输入已变化。是否用调整后的选区替换全部输入？",
"Close the existing smart selection before creating another.":"请先关闭当前智能选区，再创建新选区。",
"Close the existing smart selection before applying a template.":"请先关闭当前智能选区，再应用模板。",
"Finish or cancel the current selection before starting":"请完成或取消当前选区，再开始录入",
"Finish or cancel the current selection before applying a template":"请完成或取消当前选区，再应用模板",
"  •  Select PDF text, review, then type into another app":"  •  PDF 框选、校对、键盘录入",
"Hotkeys…":"快捷键…","Open PDF…":"打开 PDF…","Append selections":"追加选区",
"Apply selection to pages…":"批量应用选区…","Templates…":"选区模板…","Open or drop a PDF file here.":"点击打开或拖入 PDF 文件。",
"No document • Drag a rectangle over a text column":"未打开文档 • 拖动矩形框选文字列",
"Copy selection":"复制选区","Input text":"待录入文本","Clear":"清空","Copy":"复制","Select all":"全选",
"Review":"校对","Undo":"撤销","Cut":"剪切","Paste":"粘贴","Preset":"预设",
"Choose preset…":"选择预设…","Save preset…":"保存预设…","Input settings":"输入设置",
"After each row":"换行操作","Mode":"模式","Char delay (ms)":"字符间隔 (ms)","Row delay (ms)":"行间隔 (ms)",
"Countdown (s)":"倒计时 (秒)","Start row":"起始行","End row (0=all)":"结束行 (0=全部)",
"Key gap (ms)":"按键间隔 (ms)","Before row (ms)":"行首等待 (ms)","Custom keys":"自定义按键",
"Edit sequence…":"编辑序列…","Apply row action after final row":"最后一行也执行换行",
"Ignore blank rows":"忽略空行","Trim leading and trailing whitespace":"去除行首尾空格",
"Auto Double Enter for date rows":"日期列自动双回车","Confirm before switching (date popup)":"切换前弹窗确认",
"Key gap applies between row keys. Custom: Enter, Down, Tab, NumPad Down, NumPad 2. Num Lock OFF for NumPad Down; ON for NumPad 2.":"按键间隔用于串联按键；小键盘向下需关闭 Num Lock，小键盘数字 2 需开启 Num Lock。",
"Enter":"单回车","Single Enter":"单回车","Double Enter":"双回车","Down":"向下","NumPad Down":"小键盘向下","NumPad 2":"小键盘数字 2","Tab":"Tab 制表键",
"Enter → Tab":"回车 → Tab","Down → Enter":"向下 → 回车","Custom":"自定义","None":"无操作","Automatic":"自动","Manual":"手动",
"Sage 50 (Double Enter)":"Sage 50（双回车）","Excel (Down)":"Excel（向下）","Notepad (Enter)":"记事本（回车）",
"Ready":"就绪","Countdown":"倒计时","Running":"输入中","Waiting":"等待下一行","Stopped":"已停止","Completed":"已完成",
"Start / Next":"开始 / 下一行","Emergency stop":"立即停止","Global hotkeys":"全局快捷键",
"Start":"开始","Stop":"终止","Cancel":"取消","Apply":"应用","Close":"关闭",
"Select a rectangle before applying it to pages":"请先框选区域，然后批量应用",
"Batch capture — review before applying":"批量提取 • 应用前校对",
"Review page counts and previews. Select only the desired rows of this page list; skipped pages never contribute text.":"检查页数与预览；只选择需要的页面，跳过的页面不会贡献文字。",
"Page":"页码","Rows":"行数","Status":"状态","First / last value":"首行 / 末行","Select at least one successful page.":"请至少选择一个成功提取的页面。",
"Apply selected pages":"应用所选页面","Select valid pages":"选择有效页面","Deselect all":"取消全选",
"Ready for review":"待校对","Different page size — skipped":"页面尺寸不同，已跳过","No selected text — skipped":"无选区文字，已跳过",
"Batch cancelled; original input unchanged":"批量提取已取消；原始输入未改变",
"No input rows to review":"没有需要校对的输入行","Review input rows — read only":"逐行校对 • 只读",
"Repeated values and non-amount text are informational. No original text is changed. Subtotal includes recognized amount rows only.":"重复值和非金额提示仅供参考，不修改原文。小计只包含识别出的金额。",
"Row":"行号","Raw text":"原始文本","Recognized amount":"识别金额","Review note":"校对提示","Blank":"空行","Non-amount":"非金额","Repeat (check)":"重复（请核对）","Same amount (check)":"金额相同（请核对）",
"Existing input confirmed for use":"已确认使用现有输入","Use reviewed input from previous document":"使用上一份文档的已校对文本",
"Name this input preset (key sequence and delays only):":"为输入预设命名（只保存按键和延迟）：","Replace the existing preset?":"替换现有预设？",
"Drop a PDF file":"请拖入 PDF 文件","PDF files":"PDF 文件","All files":"所有文件",
"Previous input retained. Select new text or use Review to confirm it before typing.":"保留了上一份输入；请重新框选或校对确认后再录入。",
"Drag over the text column":"拖动框选文字列","No selectable text layer on this page. OCR is not used.":"此页没有可选文字层；程序不使用 OCR。",
"Review extracted values on the right":"请在右侧核对提取内容","No text in this rectangle; existing input retained":"选区无文字；保留现有输入",
"Date rows detected":"检测到日期列","All non-empty rows are valid dates.\nChoose the row action.":"所有非空行均为有效日期。\n请选择换行方式。",
"Switch to target window":"请切换到目标窗口","Focus the external target window":"请聚焦外部目标窗口","All selected rows entered":"全部选定行已录入",
"Manual mode: Start/Next hotkey sends next row":"手动模式：按开始键录入下一行",
"Target window changed; stopped. Check target and choose Start row before starting again":"目标窗口变化，已终止。重新开始前请检查目标和起始行。",
"Stopped; check target row and Start row before pressing Start again":"已终止；再次开始前请检查目标行和起始行。",
"No external target; focus the target and press Start again":"没有外部目标窗口，请聚焦目标后重新开始。",
"Focus changed; stopped. Check target and Start row before starting again":"焦点变化，已终止。请检查目标及起始行后再开始。",
"Previous document input retained; select new text, edit it or explicitly confirm Review first":"保留上份文档的输入，请重新框选、编辑或校对确认后再开始。",
"Windows keyboard input or emergency stop hotkey unavailable":"Windows 键盘输入或紧急终止快捷键不可用",
"Focus the target first, or click Start and switch during countdown":"先聚焦目标，或点击开始后在倒计时中切换。",
"Emergency stop hotkey lost; run stopped":"紧急终止快捷键失效，已停止。",
"Preview only on this OS — Windows is required for keyboard input and hotkeys.":"此系统仅支持预览；模拟键盘和全局快捷键需要 Windows。",
"Drag-and-drop unavailable; use Open PDF":"拖放不可用，请通过打开 PDF 导入",
"An input run is already active":"已有输入任务正在运行","Enter or extract some text first":"请先输入或提取文字",
"Start row exceeds total rows":"起始行超过总行数","End row exceeds total rows":"结束行超过总行数",
"Start row must be >= 1":"起始行必须至少为 1","End row must be 0 (all) or at least Start row":"结束行须为 0（全部）或不小于起始行",
"No rows match current settings":"没有符合当前设置的行","Invalid input mode or action":"无效输入模式或按键操作",
"Character delay":"字符间隔","Line delay":"行间隔","Key gap":"按键间隔","Pre-input delay":"行首等待",
"Custom sequence needs 1–20 supported keys":"自定义序列需要 1–20 个支持的按键",
"Key gap must be 0–5000":"按键间隔必须在 0–5000 毫秒内",
"Choose two different function keys from F1–F11":"请选择两个不同的 F1–F11 功能键",
"Enter a unique custom profile name (1–60 characters)":"请输入唯一预设名称（1–60 个字符）",
"Enter a template name (1–60 characters)":"请输入模板名称（1–60 个字符）",
"Invalid template geometry":"模板选区尺寸或坐标无效","Template contains invalid settings":"模板含无效设置",
"Template page size differs from this page; draw a new selection":"模板页面尺寸与当前页面不同，请重新框选",
"Open a PDF before applying a template":"应用模板前请打开 PDF","No text in this template selection; existing input retained":"模板选区无文字；保留现有输入",
"Template applied. Review extracted text before starting.":"已套用模板，开始前请校对提取内容。",
"PDF selection templates":"PDF 选区模板","Save only selection geometry and input settings. No PDF text or file paths are stored.":"只保存选区位置和输入设置，不保存 PDF 内容或文件路径。",
"Template":"模板","Page size (pt)":"页面尺寸 (pt)","Draw a PDF selection first.":"请先框选 PDF 区域。",
"Template name (avoid customer information):":"模板名称（请勿填写客户信息）：","Replace this template?":"替换此模板？","Delete this template?":"删除此模板？",
"Save selection…":"保存选区…","Apply template":"应用模板","Delete":"删除",
"Edit custom sequence":"编辑自定义按键序列","Add keys in the order they should be sent.":"按实际发送顺序逐个添加按键。",
"Add":"添加","Move up":"上移","Move down":"下移","Remove":"移除","Save sequence":"保存序列",
"Enter pages such as 1-5 or 1,3,5":"请输入页码，例如 1-5 或 1,3,5",
"Use page numbers or ranges, such as 1-5,8":"请输入页码或范围，例如 1-5,8",
"Select at most 200 pages per batch":"每次最多选择 200 页",
"Invalid page size":"页面尺寸无效","PDF has no pages":"PDF 没有页面","Invalid page coordinate transform":"页面坐标转换无效",
"Zoom outside supported range":"缩放超出支持范围","Page too large at this zoom; zoom out":"当前缩放下页面过大，请缩小",
"NumPad Down requires Num Lock OFF; change it and check the Start row before starting again":"小键盘向下要求关闭 Num Lock；调整后检查起始行再开始。",
"NumPad 2 requires Num Lock ON; change it and check the Start row before starting again":"小键盘数字 2 要求开启 Num Lock；调整后检查起始行再开始。",
"Release Shift/Ctrl/Alt/Win, then check the Start row before starting again":"请松开 Shift/Ctrl/Alt/Win，检查起始行后再开始。",
"Windows rejected input; check permissions/target, then check the Start row before starting again":"Windows 拒绝输入，请检查权限及目标窗口，核对起始行后再开始。",
"Partial Windows input; check the target text before restarting":"Windows 仅完成部分输入，请核对目标内容后再开始。",
"Keyboard injection is Windows-only":"仅 Windows 支持键盘模拟","Global hotkeys are Windows-only":"仅 Windows 支持全局快捷键",
}
ZH.update({
"Confirm start with two hotkey presses":"双 F8 确认启动",
"{key} again to start · Move mouse to cancel":"再按 {key} 开始 · 移动鼠标取消",
"Press start hotkey again to confirm":"再次按启动快捷键确认",
"Confirmation reset; press start hotkey again":"确认已重置，请再次按启动快捷键。",

"Choose row action":"请选择换行方式","All non-empty rows are valid dates.":"所有非空行均为有效日期。",
"Select how each input row ends.":"请选择每行结束后的回车方式。",
"Target focus changed; press F8 again":"目标焦点已变化，请重新按 F8。",
"Cannot show start prompt; press F8 again":"无法显示启动提示，请重新按 F8。",
"Generate numbers…":"生成数字…","Generate numbers":"生成数字",
"Starting value":"起始数值","Increment":"每次递增数","Number of rows":"行数",
"Generate and replace":"生成并替换",
"Replaces input text. Undo restores the previous content.":"生成后替换输入文本；可通过撤销恢复原内容。",
"Enter plain numbers (up to 30 characters), using a decimal point if needed.":"请输入普通数字（最多 30 个字符），如需小数请使用小数点。",
"Row count must be a whole number from 1 to 10000.":"行数须为 1 至 10000 之间的整数。",
})
ZH.update({
"Custom: click Add, then press one key. Key gap is between keys.":"自定义：点击添加，再按一个键。按键间隔作用于串联操作。",
"Click Add, then press one key. Each click adds one key at the end.":"点击添加，再按一个键；每次只追加一个按键到末尾。",
"Ready to add":"待添加","Cancel add":"取消添加","Press one key…":"请按一个键…",
"Custom sequence is full":"自定义序列已达上限","Press one key without modifiers":"请单独按一个键，不使用组合键",
"Unsupported single key; choose a standard keyboard key":"不支持此单键，请按标准键盘按键",
"A custom sequence cannot contain the Start or Stop hotkey":"自定义序列不能包含开始或终止快捷键",
"Escape":"Esc","Backspace":"退格","Space":"空格","Up":"向上","Left":"向左","Right":"向右","Home":"Home 行首",
"End":"End 行尾","Page Up":"上一页","Page Down":"下一页","Insert":"插入","Delete":"删除",
"Minus":"减号 (-)","Equals":"等号 (=)","Comma":"逗号 (,)","Period":"句号 (.)","Slash":"斜杠 (/)",
"Backslash":"反斜杠","Left bracket":"左方括号","Right bracket":"右方括号","Semicolon":"分号",
"Apostrophe":"单引号","Grave":"反引号","NumPad Enter":"小键盘回车","NumPad Divide":"小键盘除号",
"NumPad Multiply":"小键盘乘号","NumPad Minus":"小键盘减号","NumPad Plus":"小键盘加号",
"NumPad Decimal":"小键盘小数点",
"Invalid date (check)":"日期无效（请核对）","Invalid dates, blanks and repeats are hints. Original text is unchanged.":"日期无效、空行及重复仅供核对，不修改原始文本。",
"Blanks and repeats are hints, not errors. Original text is unchanged.":"空行和重复仅供参考，并非错误；不修改原始文本。",
"Dates":"日期","Amounts":"金额","Text":"文本"
})
for n in range(10):ZH[f"NumPad {n}"]=f"小键盘数字 {n}"
for nav,label in {"Insert":"插入","End":"行尾","Down":"向下","Page Down":"下一页","Left":"向左","Begin":"中间",
    "Right":"向右","Home":"行首","Up":"向上","Page Up":"上一页","Delete":"删除"}.items():ZH[f"NumPad {nav}"]=f"小键盘{label}"

PATTERNS=[
(r"Source: page (\d+) • input row (\d+)","原文：第 {0} 页 • 输入第 {1} 行"),
(r"Appended page (\d+): (\d+) rows • (.+)","已追加第 {0} 页：{1} 行 • {2}"),

(r"Added: (.+)","已添加：{0}"),
(r"Date review: (\d+) rows • (\d+) valid dates","日期校对：{0} 行 • {1} 行有效日期"),
(r"Text review: (\d+) rows","文本校对：{0} 行"),
(r"(NumPad .+) requires Num Lock (ON|OFF); change it and check the Start row before starting again","{0} 需要 Num Lock {1}；调整后检查起始行再开始。"),
(r"Start  (F\d+)","开始  {0}"),(r"Stop  (F\d+)","终止  {0}"),
(r"(F\d+) Start / Next   •   (F\d+) Stop","{0} 开始 / 下一行   •   {1} 终止"),
(r"(\d+) rows • Data remains unchanged unless you enable a cleanup option","{0} 行 • 除非启用清理选项，否则保留原数据"),
(r"(\d+) rows","{0} 行"),(r"Reading (\d+) of (\d+) pages","正在读取 {0}/{1} 页"),
(r"Ready: (\d+) selectable pages; (\d+) skipped\. Review before applying\.","就绪：{0} 页可选；{1} 页跳过。应用前请核对。"),
(r"Apply this rectangle to pages \(1–(\d+)\)\. Use 1-5,8\. Review each page before applying\.","应用选区到页面（1–{0}）。例如 1-5,8。应用前请逐页校对。"),
(r"Batch: (\d+) rows from (\d+) pages; Undo restores prior text","批量结果：{1} 页，共 {0} 行；撤销可恢复原文本"),
(r"(\d+) rows • (\d+) recognized amount rows • amount subtotal: (.+)","{0} 行 • {1} 行为金额 • 金额小计：{2}"),
(r"Selection: (\d+) rows • (.+)","选区：{0} 行 • {1}"),
(r"Page range must be 1–(\d+)","页码范围必须为 1–{0}"),
(r"Starting in ([\d.]+)s • focus target","{0} 秒后开始 • 请聚焦目标"),
(r"For the next manual row, focus target and press (F\d+)","手动输入下一行：聚焦目标后按 {0}"),
(r"Source row (\d+) / (\d+)  •  (\d+)/(\d+) entered • char (\d+)","源行 {0}/{1} • 已录入 {2}/{3} 行 • 字符 {4}"),
(r"Row (\d+) / (\d+)","第 {0}/{1} 行"),
(r"(\d+)–(\d+) keys\. Stop \((F\d+)\) remains available between keys\.","支持 {0}–{1} 个按键；两键之间仍可用 {2} 终止。"),
(r"Could not open PDF: (.+)","无法打开 PDF：{0}"),
(r"Read error \((.+)\) — skipped","读取错误（{0}）— 已跳过"),
(r"Could not register keys: (.+); original keys restored","无法注册快捷键：{0}；已恢复原快捷键"),
(r"(F\d+) unavailable \(already registered\?\)","{0} 不可用（可能已被占用）"),
(r"(.+) must be (\d+)–(\d+)","{0} 必须在 {1}–{2} 范围内"),
(r"(.+) — stopped; inspect the target before starting again","{0} — 已终止；再次开始前请检查目标"),
(r"([^•]+) • (Drag over the text column|Click two corners to select|Click the second corner \(Esc to cancel\)|Drag handles to adjust; × closes selection|No selectable text layer on this page\. OCR is not used\.)","{0} • {1}"),
]

def translate(language,text):
    if language!="zh" or not isinstance(text,str):return text
    if text in ZH:return ZH[text]
    for pattern,fmt in PATTERNS:
        match=re.fullmatch(pattern,text,flags=re.DOTALL)
        if match:
            return fmt.format(*(ZH.get(part,part) for part in match.groups()))
    # Review notes may combine independent informational flags.
    if ", " in text and all(part in ZH for part in text.split(", ")):
        return "，".join(ZH[part] for part in text.split(", "))
    return text

def choice_labels(language,options):
    labels=[]
    for i,v in enumerate(options):
        label=translate(language,v)
        if label in labels:label=f"{label} [{i+1}]"
        labels.append(label)
    return tuple(labels)
