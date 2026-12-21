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

### 1 需求调研
**项目位置确认**（第一问）：候选一律**有序列表**编号呈现（用户回复编号即可），末项留"其他路径"自报——默认
`~/Desktop/<slug>/`（需向 Windows 办公套件直传文件的场景推荐桌面）；项目文件夹 = 最终 pptx + 工作目录
`.slidesmith/`（策划稿/按页代码）的住址，确认后整场不再变。
顾问式反问，一次问齐：受众/场合/时长→页数建议；必讲内容；风格倾向；素材与数据来源。
读完用户材料后若缺时效/行业数据，**一次性**列出检索缺口请用户确认（`research_default: auto`；`never` 则全部走占位符）。

### 2 检索（深度按 EXTEND `research_depth`；standard/deep 派 subagent）
- `snapshot`：单轮搜索取摘要上稿，来源默认 medium
- `standard`（默认）：上页数字逐条 fetch 原始页面确认；多口径冲突写明 deck 采用哪边
- `deep`：关键数字 ≥2 独立源交叉 + 来源分级（官方>机构>社区，农场只可旁证）+ 废弃清单进 `rejected`；low 降级定性或 [PLACEHOLDER]。公开演讲/付费培训场景主动建议本档并报成本
每条资料记 `research.json`：`{id, source, url?, date, 关键数据, 口径, confidence, corroboratedBy?}`。
`citation_mode: footer+notes` 时页面放**自然表述**的来源脚注（如「数据来源 GitHub，2026-12-21 实时」），
完整引用落 speaker notes；`[SRC:id]` 是策划稿内部追踪标签，**禁止原样出现在页面上**（2026-12-21 走查反哺）。

### 3 金字塔大纲
结论先行/以上统下/归类分组/逻辑递进。产出封面+目录+分部+逐页标题+结尾页，页数与人确认。有时长需求的：目标时长在此定，策划稿按页配速并对总（含 Q&A 缓冲）。

### 4 策划稿（唯一硬人审 gate）
每页一张便利贴：核心信息、Bento 布局（见 `references/bento-layouts.md`）、逐卡片内容与图表类型、
素材需求、数据标签、页类型（native|hero）、notes 要点、卡片矩形坐标（1280×720 px，供 lint manifest）。
- 呈现：全盘摘要表（页码|核心断言|类型|素材|占位符预警|时长）+ 按章分组正文，每页 ≤8 行；>12 页按章分批审；时长预算对照目标（偏差 >10% 回本层调整）
- **数据纪律**：图表数字必须 `[SRC:research.id]` 或 `[CALC]` 可溯，否则 `[PLACEHOLDER]`；
  `allow_placeholder: false` 时占位符阻断交付。**编造数字和图片路径是红线。**
- 素材四级瀑布在此声明缺口：用户素材 > 生图 hook（EXTEND.assets.image_gen_hook）> 图标/原生图表 > 纯 Bento 矢量
- **不定稿不写一行生成代码。** 用户明说"直接生成"才跳过。

### 5 设计执行（代码派 subagent，目录契约 `.slidesmith/<slug>/`）
- `theme.json` 从 EXTEND 字体方案 + 用户配色生成，**冻结**；章节模块只读
- 章节模块 `chapters/chNN.mjs` 导出 `buildChapter(pres, ctx)`，坐标全走 `ctx.coords`，
  颜色全走 `ctx.theme.colors`，图片只走 `ctx.assets`——build.mjs 静态门禁会拦违规
- native 页：pptxgenjs 直写；卡片=roundRect+theme shadow；图表只用 bar/line/pie 等基础类型；
  行距一律显式 `lineSpacing = fontSize × theme.LINE_FACTOR`；fontSize 一律显式（最小 12pt）
- hero 页：无字 SVG（禁 `<text>`/`<tspan>`）→ `qa_raster.mjs` 2x PNG → 整页底图 + 原生文本框叠字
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
  阴影渐变图表的引擎级失真豁免不判。`cjk_mode: compat` 时预览是近似的，交付前明示。
- 问题页：只重写该页模块 → 只重跑 build → 只复查变更页。
- **熔断**：同页同错 2 轮不收敛 → 停手，生成最小结构修正提案（拆页/删词/换版式/标
  `WAIVED_METRIC_DRIFT` 保留），整轮汇总一张决策表，**单次**问用户；确认后的修改独立验真 1 次。
  QA 无权静默修改策划稿定稿内容。
- `render_engine: none`：跳过 b/c 并向用户明示"本 deck 未过视觉预检"。

### 7 交付
输出路径 + 逐页 QA 结论 + 字体风险行 + `.slidesmith/<slug>/` 保留声明（单页修改靠它）。
后续修改按模式路由进 edit/restyle。

## 字体纪律（每 deck 必做）

- 槽位制：`patch_fonts.py` 负责把 latin/ea 写进 slides/theme/charts 三处 XML（pptxgenjs 只写 latin）
- family name 用 detect/init 实测值，不用想当然的名字；思源黑体跨 OS 名字不一致是已知陷阱
- `fidelity` 路：QA 预览即真渲染；`compat` 路（微软雅黑）：QA 是近似，溢出判定 advisory，交付前提醒人工过一遍
- pptxgenjs 的坑（实测沉淀，违反会坏文件）：hex 不带 `#`、transparency 与 opacity 别混、
  shadow 对象不复用、负 offset 会损坏文件、组合图必须 valAxes+catAxes 成对、
  一文件一实例、坐标只用 `ctx.coords`（严禁裸 13.33，必须 1280/96）

## 选项（EXTEND.md 三层覆盖：当次参数 > EXTEND > 内建默认）

renderer / fonts(cjk_mode+slots+slack) / research_default / qa_max_fix_rounds(2) /
qa_batch_size(4) / citation_mode / speaker_notes / defaults(language/aspect/output_dir) /
delivery / assets(icon_pack/image_gen_hook)。任何降级（none 渲染器、缺字体、占位符交付）必须显式告知用户。

## 禁止事项

自动更新本 skill · 静默覆盖用户手改的 deck · 编造数据/素材路径 · 绕过策划稿 gate 直接生成 ·
在章节代码里裸写颜色/路径/坐标换算 · 提交信息提及任何 AI 工具
