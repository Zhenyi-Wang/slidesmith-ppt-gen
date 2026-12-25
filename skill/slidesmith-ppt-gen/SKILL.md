---
name: slidesmith-ppt-gen
description: >
  Generate native, fully editable PowerPoint (.pptx) decks from a topic:
  consultant-style requirement interview, optional web research, pyramid
  outline, a human-reviewed planning board (sticky-note wall) as the sole
  content/layout truth source, then pptxgenjs generation with CJK font-slot
  discipline and a triple QA gate (structural validation, local rendering,
  page-by-page multimodal visual inspection). Use when the user asks to
  create / build / generate a PPT, 幻灯片, 演示文稿, deck, slides,
  presentation, or to edit or redesign pages of an existing deck.
version: 0.1.0
license: Apache-2.0
---

# slidesmith-ppt-gen — plan-first native .pptx generation

设计真相源在仓库 `docs/design-v2.md`（本文件是运行时蒸馏版）。
先读 `{baseDir}/EXTEND.md`；不存在 → 停下来引导用户跑 init（AGENTS.md 有全流程），不要猜配置。

## 模式路由（先于一切）

| 请求 | 模式 | 路径 |
|---|---|---|
| 从主题/大纲做新 deck | `create` | 下面七段全跑 |
| 改已有 deck 的小处（字/图/表数据） | `edit` | 读用户文件 → 对账 → OOXML 安全替换，只动目标页 |
| 重新设计已有 deck 的某几页 | `restyle` | 抽内容 → 回填策划稿 → 单页重生成 → 写回用户文件 |
| 用户给了公司模板 | `create` 变体 | theme 从模板提取，输出保持模板母版 |

`edit`/`restyle` 的第一动作永远是**对账**：把用户手改过的文件与策划稿 diff，
列出改动清单给人确认。用户文件优先于一切中间产物，绝不静默覆盖。

## 七段管线（create）

### 0 启动自检
读 EXTEND.md，一句话报告运行模式（渲染器/字体策略/hero 策略）。
每次生成前核对 EXTEND.md 所选字体仍在系统中（Linux `fc-list` 等）——被卸载即停，不静默降级。

### 1 需求调研（一次一个问，像跟熟人聊清楚再做）
参考 brainstorming 的谈法：**先读再问、一次只问一个**。
- **先看材料**：用户给的文档/链接/上下文先读完再开口；材料答过的不问，已经拍板的不重开。
- **一次只问一个**：一轮只抛一个问题，等回答再顺着往下问；顺序跟着回答走，不照清单念。
- **提问尽量给选项**：每个问题都尽量配 2–4 个具体选项，让用户少打字、有思路；每项写清样子和取舍，并标出推荐；用户说「你定」就直接定完继续。还没弄清「为什么讲、讲给谁」时也可以先开放问，但附上常见方向帮用户起头，同时欢迎自述。
  - 优先调用 `AskUserQuestion` 等内置提问工具；
  - 工具不可用、或用户禁用/表示不喜欢用时，改用编号列表直接发在正文：每行一项 `1. xx`、`2. xx`、`3. xx`，末行 `其他，直接回复我`。
- **说清为什么问**：每个问题附一句这个答案会改变什么（自然语言，别套模板）。
- **边说边复述**：每确定一块（受众与目的、必讲内容、风格、出处要求…），用两三句话复述成你的理解让用户纠正，再进入下一块。
- **流程性的事自己拍板**：项目位置默认 `~/Desktop/<slug>/`（最终 pptx + 工作目录 `.slidesmith/` 都放这；要直传 Windows 办公套件推荐桌面），开头一句话告知即可，用户没意见就不问；`<slug>` 取主题短英文。

调研要自然带到的信息（territory 不是脚本，能自己判断或用户已答的跳过）：
- 为什么讲、讲给谁、听完希望他们记住或做什么；场合与时长 → 给出页数建议（说清建议几页、为什么）
- **背景轻扫（recon，可选，2026-12-25 加）**：放在「弄清讲给谁、为什么讲」之后、内容重心/风格/比例/出处/素材/检索强度之前。问一句要不要先快速扫一眼公开资料；用户说「不熟 / 你定 / 没想法」默认做，纯观点或用户给了充分材料可跳过。
  轻扫 = 3–5 次搜索、1–2 分钟，只求广度（领域常见讨论、套路与反例、权威来源、可能的内容方向），**不逐条核原页、不放硬数字上稿**；要点存 `.slidesmith/<slug>/recon.md`，只用来把后面的选项起好、帮用户想清楚，不进 `research.json`、不上页面。扫完再问后面的问题，选项可贴着领域真实情况给
- 必讲内容与手上的素材（文档/数据/图），缺什么素材
- 风格倾向（给 2–3 个具体参照：暖纸编辑风 / 深色科技风 / 浅色商务…）
- 画面比例：默认 `16:9`；可选 `16:10`、`4:3` 或自定义 `宽:高`。横版通用规则：宽固定 1280 px，高 = round(1280×h/w)（16:9→1280×720，16:10→1280×800，4:3→1280×960）；任意横版比例都行，极端窄长比例版式会挤、竖版不建议（先提醒）。选定后写进策划稿头部并覆盖 `defaults.aspect`
- **出处与参考页（每份 deck 必问清楚，通常和风格/数据一起问）**：
  - 整份 PPT 对出处的要求三选一：`不用`（不标来源）/ `普通`（页面自然表述脚注 + 完整引用进 notes，默认）/ `按规范`（GB/T 7714-2015、APA 7、MLA、Chicago 或公司模板；同时问清落到哪：脚注/备注/参考页）
  - 最后要不要加一页 `参考页（References）`：要 / 不要。要的话由 `research.json` 自动生成——普通档按「[序号] 机构或作者. 标题. 出处, 日期. URL」著录（简化通用式，接近 APA/Chicago 网页条目，不属任何正式标准；要正式标准选「按规范」），规范档按所选规范，条数多自动续页
  - 给推荐和理由：对外或正式分享 → 普通 + 参考页；内部轻分享 → 普通（参考页可选）；不检索的纯观点 deck → 不用
  - 结果写在策划稿头部（`出处要求` / `参考页`），并覆盖 EXTEND 的 `citation_mode` / `citation_style` / `reference_page`；EXTEND 里 `reference_page` 已设 `always`/`never` 时直接沿用、不再问，是 `ask` 才问
读完用户材料后若缺时效/行业数据，**一次性**列出检索缺口请用户确认（`research_default: auto`；`never` 则全部走占位符）。
- **检索强度（`research_depth`）必问**：三挡给用户选——`snapshot` 快照（单轮搜索取摘要，草稿 / 内部速览）/ `standard`（默认：每个上页数字 fetch 原页核对）/ `deep`（关键数字 ≥2 独立源交叉 + 来源分级，成本约 standard 的 2 倍；对外正式、付费培训主动建议这一挡并说明成本）。每挡写清换来什么、花多久；给推荐；EXTEND 已设默认且用户没异议才一句带过
- **收尾加一步：结构草图（粗版式，检索前，2026-12-25 加）**：需求谈完别直接开查，先给用户一张一屏看完的骨架——
  - 分几块、每块大概几页、每块时长（现场讲用分钟；自读材料给预计阅读分钟并标「自读」）
  - 每块标数据需求与检索挡位：`不查` / `snapshot` / `standard` / `deep`
  - 用户 30 秒能拍板；它就是检索的范围表：只查标了数据的块、按块分挡（全局挡位只是默认，可在草图上逐块覆盖），省时间也不会把该查的查浅；第 3 段正式大纲以它为基础

### 2 检索（范围与逐块挡位按结构草图；深度默认 EXTEND `research_depth`；standard/deep 派 subagent）
- `snapshot`：单轮搜索取摘要上稿，来源默认 medium
- `standard`（默认）：上页数字逐条 fetch 原始页面确认；多口径冲突写明 deck 采用哪边
- `deep`：关键数字 ≥2 独立源交叉 + 来源分级（官方>机构>社区，农场只可旁证）+ 废弃清单进 `rejected`；low 降级定性或 [PLACEHOLDER]。公开演讲/付费培训场景主动建议本档并报成本
每条资料记 `research.json`：`{id, source(机构/作者), title?, site?, url?, date, accessed?, 关键数据, 口径, confidence, corroboratedBy?}`。
`citation_style` 为规范档时补齐该规范要的著录字段（GB/T 7714 要文献类型标识 + 引用日期；APA 要作者/年份/标题/来源）；参考页只列被正文 `[SRC]` 引用过的条目。
**检索后复盘门（2026-12-25 加）**：检索回来先对照已确认的结构骨架复盘，满足任一条才停下来给用户一份**变更提案**——① 关键数字与既定说法冲突、撑不起那页；② 某块没料可写或要重排；③ 明显更好的结构或角度。提案写清哪里变、依据哪条来源、对页数和时长的影响，给选项等用户确认；没冲突直接进大纲。
开关 `workflow.research_revision`：`ask`（默认，停下来问）| `auto`（按更优方案直接改，大纲里逐条标出与骨架的差异）| `off`（按原提纲走，疑虑留到策划稿里提）。内部材料也用 `ask`——照样会打架，遇到问题需要澄清
`citation_mode: footer+notes` 时页面放**自然表述**的来源脚注（如「数据来源 GitHub，2026-12-21 实时」），
完整引用落 speaker notes；`citation_mode: none`（用户选「不用」）连脚注也不上台；`[SRC:id]` 是策划稿内部追踪标签，**禁止原样出现在页面上**（2026-12-21 走查反哺）。

### 3 金字塔大纲
结论先行/以上统下/归类分组/逻辑递进。产出封面+目录+分部+逐页标题+结尾页+（启用参考页时）参考页，页数与人确认。有时长需求的：目标时长在此定，策划稿按页配速并对总（含 Q&A 缓冲）。

### 4 策划稿（唯一硬人审 gate）
每页一张便利贴：核心信息、Bento 布局（见 `references/bento-layouts.md`）、逐卡片内容与图表类型、
素材需求、数据标签、页类型（native|hero）、notes 要点、卡片矩形坐标（按所选画布的设计 px，默认 1280×720，供 lint manifest）。
- 呈现：全盘摘要表（页码|核心断言|类型|素材|占位符预警|时长）+ 按章分组正文，每页 ≤8 行；>12 页按章分批审；时长预算对照目标（偏差 >10% 回本层调整）
- **数据纪律**：图表数字必须 `[SRC:research.id]` 或 `[CALC]` 可溯，否则 `[PLACEHOLDER]`；
  `allow_placeholder: false` 时占位符阻断交付。**编造数字和图片路径是红线。**
- **参考页（启用时）也写便利贴**：`layout: stack`，每页 8–10 条、超了自动续页；内容由 `research.json` 生成
  （排序：普通档按正文首次引用顺序，规范档按所选规范；不把 `[SRC:id]` 标签印上页），著录样例先给人确认一次
- 素材四级瀑布在此声明缺口：用户素材 > 生图 hook（EXTEND.assets.image_gen_hook）> 图标/原生图表 > 纯 Bento 矢量
- **不定稿不写一行生成代码。** 用户明说"直接生成"才跳过。

### 5 设计执行（代码派 subagent，目录契约 `.slidesmith/<slug>/`）
- `theme.json` 从 EXTEND 字体方案 + 用户配色生成，**冻结**；章节模块只读。写进 `canvas: {w, h}`（按调研选的比例，缺省 1280×720；build.mjs 读它设幻灯片尺寸与页码位置，lint.json 也写同一份 `canvas`）；章节坐标按该画布设计
- 章节模块 `chapters/chNN.mjs` 导出 `buildChapter(pres, ctx)`，坐标全走 `ctx.coords`，
  颜色全走 `ctx.theme.colors`，图片只走 `ctx.assets`——build.mjs 静态门禁会拦违规
- native 页：pptxgenjs 直写；卡片=roundRect+theme shadow；图表只用 bar/line/pie 等基础类型；
  行距一律显式 `lineSpacing = fontSize × theme.LINE_FACTOR`；fontSize 一律显式（最小 12pt）
- hero 页：无字 SVG（禁 `<text>`/`<tspan>`）→ `qa_raster.mjs` 2x PNG → 整页底图 + 原生文本框叠字
- 参考页：章节模块从 `../research.json` 读条目生成（Node 22：`import research from '../research.json' with { type: 'json' }`）；
  条目编号连续，标题/URL 按宽度断行，超出一页自动续页
- 页眉/页脚/页码归 build.mjs，章节禁止自绘
- 完成后跑：`node build.mjs --deck .slidesmith/<slug> --out <deck>.pptx`

### 6 QA 三重门（顺序执行）
```bash
python3 scripts/patch_fonts.py <deck>.pptx --latin <latin> --ea "<ea family>"
python3 scripts/validate_lite.py <deck>.pptx          # a. 结构校验，不过不出文件
python3 scripts/render.py <deck>.pptx --outdir thumbs/ # b. 渲染出图（engine 按 EXTEND）
python3 scripts/bento_lint.py <deck>.pptx --manifest lint.json  # c1. 几何断言
```
- c2. 多模态逐页目检（4 页/批，可派 subagent）：只判**溢出/重叠/残缺/越界/跨页风格一致**；
  阴影渐变图表的引擎级失真豁免不判。启用参考页时加查：编号连续、条目与正文引用对得上、长标题/URL 换行不溢出。
  `cjk_mode: compat` 时预览是近似的，交付前明示。
- 问题页：只重写该页模块 → 只重跑 build → 只复查变更页。
- **熔断**：同页同错 2 轮不收敛 → 停手，生成最小结构修正提案（拆页/删词/换版式/标
  `WAIVED_METRIC_DRIFT` 保留），整轮汇总一张决策表，**单次**问用户；确认后的修改独立验真 1 次。
  QA 无权静默修改策划稿定稿内容。
- `render_engine: none`：跳过 b/c 并向用户明示"本 deck 未过视觉预检"。

### 7 交付
输出路径 + 逐页 QA 结论（含参考页）+ 字体风险行 + `.slidesmith/<slug>/` 保留声明（单页修改靠它）。
后续修改按模式路由进 edit/restyle。

## 字体纪律（每 deck 必做）

- 槽位制：`patch_fonts.py` 负责把 latin/ea 写进 slides/theme/charts 三处 XML（pptxgenjs 只写 latin）
- family name 用 detect/init 实测值，不用想当然的名字；思源黑体跨 OS 名字不一致是已知陷阱
- `fidelity` 路：QA 预览即真渲染；`compat` 路（微软雅黑）：QA 是近似，溢出判定 advisory，交付前提醒人工过一遍
- pptxgenjs 的坑（实测沉淀，违反会坏文件）：hex 不带 `#`、transparency 与 opacity 别混、
  shadow 对象不复用、负 offset 会损坏文件、组合图必须 valAxes+catAxes 成对、
  一文件一实例、坐标只用 `ctx.coords` 的设计 px（不裸写英寸 / 13.33，换算归 coords.mjs）

## 选项（EXTEND.md 三层覆盖：当次参数 > EXTEND > 内建默认）

renderer / fonts(cjk_mode+slots+slack) / research_default / research_depth / qa_max_fix_rounds(2) /
qa_batch_size(4) / citation_mode(footer+notes|notes|none) / citation_style(plain|gb-t-7714|apa|mla|chicago|custom) /
reference_page(ask|always|never) / research_revision(ask|auto|off) / speaker_notes / allow_placeholder / defaults(language/aspect/output_dir) /
delivery / assets(icon_pack/image_gen_hook)。任何降级（none 渲染器、缺字体、占位符交付）必须显式告知用户。

## 禁止事项

自动更新本 skill · 静默覆盖用户手改的 deck · 编造数据/素材路径 · 绕过策划稿 gate 直接生成 ·
在章节代码里裸写颜色/路径/坐标换算 · 提交信息提及任何 AI 工具
