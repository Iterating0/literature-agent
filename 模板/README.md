# 模板

这是 History Agent 生成新报告的默认模板。每篇都保留「报告导读」「研究历程」「原文与阅读路线」。其余专题按本篇的科学问题选择，默认整节收起。内容作者填写研究事实、证据边界与文献编号，渲染器统一处理暖黄纸色、排版和交互。

## 生成报告

使用 Python 3.9 或更高版本。在仓库根目录运行以下命令，可将主题内容、图片和本地 PDF 打包成一份 HTML。把输出文件放在 `示例/`，用论文题名加 `history.html` 命名。

~~~powershell
python "模板/render.py" --single-file "主题资料/内容.json" "示例/论文题名history.html"
~~~

在主题资料目录编写 JSON，图片与本地 PDF 的路径相对于这个 JSON。单文件报告可单独下载、转发和离线阅读。使用外置附件时，省略 `--single-file` 并将附件随 HTML 一起交付。

调整模板后，可以直接用[已发布的示例](../示例/钽酸钾界面超导的发现与研究进展history.html)重建报告。HTML 内保留了源数据和素材。

~~~powershell
python "模板/render.py" "示例/钽酸钾界面超导的发现与研究进展history.html" "输出/钽酸钾界面超导的发现与研究进展history.html"
~~~

## 首屏的论文首页截图

有可用的目标论文 PDF 时，将该 PDF 的第一页渲染为图片，放在报告导读的题名旁。在 `cover.image` 中把 `path` 设为截图，把 `url` 设为同一份 PDF，这样点击整张图片即可打开原文。优先使用随报告保存的本地 PDF，也可使用已核对的在线 PDF 直链。出版记录可另放在 `cover.links` 中。

~~~json
{"path":"论文首页.png","alt":"目标论文首页，点击打开 PDF 原文","caption":"论文首页","url":"论文.pdf"}
~~~

交付前点击截图，核对打开的 PDF 与图中题名一致。对于没有指定论文或无法取得 PDF 的主题，使用文字封面。

## 内容字段

所有文字字段使用纯文本。引用数组 refs 填入 library.papers 中的正整数 id。每篇论文分配固定编号，多个章节可以引用同一篇。

| 字段 | 输入内容与显示规则 |
| --- | --- |
| topic、range、date_note | 页眉的主题短名、覆盖时段、页脚的检索日期或资料版本。 |
| cover | field、title、lead。可填 stamp、byline、links、hook。hook 使用 text、refs。使用论文书影时，image 填写 path、alt、caption、url，分别对应首页图片、替代文字、图注和同一篇论文的 PDF。 |
| history | label、title、events，可填 intro、focus。每个节点使用整数 year、short、text、refs。相同年份自动合并，focus 是初始展开的年份。长时段只列有事件的年份。 |
| compare | 可选专题。label 命名本篇的比较对象，title 写比较要回答的问题。items 各含 label、title、text、refs。按需填写 image（path、alt）或 value 与 meaning。可填 intro、note、focus，focus 从 1 开始。省略此字段或留空 items 会同时省略章节和导航入口。 |
| position | 有目标论文、综述或模型时使用。label、title、stamp、items，可含 intro、links、notes。每条给出后续问题 question、回看时的解释 text 及 refs。 |
| evidence | label、title、rows，可填 intro、methods。每行使用 topic、observation、limit、refs。“依据”容纳实验、理论或史料。methods 是一组 label、text。 |
| library | label、title、papers，可填 intro、routes、focus。每篇给出 id、short、title、meta、summary、url。notes 中每项用 label、text 写条件、历史关系或解释。可附加 links。每条阅读路线用 label、text、refs，可含 links。focus 填论文 id。 |

links 的每项包含 label、url。url 可用出版方网址或相对输入文件的本地路径。图片使用 PNG、JPEG 或 WebP。封面的日期与文献阵列中的发表年各自注明含义，时间线说明按观测、发表或接收的哪个日期排列。

## 阅读行为

报告导读、研究历程、原文与阅读路线常驻。其他章节默认只显示可展开的标题，各节独立开合。目录可直接打开相应章节。研究历程内仍可逐年展开；原文阅览台和每篇详细解读也可单独收起。正文引用定位到论文概要。

## 何时设置专题

先写出读者沿时间线会遇到的具体问题。若并看几个对象能解释研究为何转向，而且原文给出了各对象的依据和比较条件，就增设专题，用这个问题命名。钽酸钾篇比较晶面，因为 25 mK 是一批样品的测量下限，2.2 K 是另一晶向界面的最高转变温度。换到其他主题，可选有证据支持的理论分支或观测方法作比较。若时间线已经讲清楚，或材料不足以支撑并读，直接省略专题。理解主线所必需的条件仍写进导读或历史节点，读者合上全部专题也能理解结论。

长书目保留双栏选择器。小屏将选择器放在概要上方，并把证据矩阵改成逐行对照。要改变样式或行为，分别修改 style.css、reader.js 后重新生成。
