# slidesmith-ppt-gen 设计文档 v2

状态：设计定稿（2026-12-19，经 2 轮对抗评审迭代；2026-12-25 增补：调研逐问、出处/参考页、画布比例）。本文档是开发的单一真相源；SKILL.md 是它的运行时蒸馏版。

## 1. 定位

公开分发的 CLI-agent skill：从主题生成**原生可编辑的 .pptx**，交付对象 Microsoft Office（WPS 规则级兼容）。

差异化（2026-12-19 四路调研确认为真空白）：
- CJK 字体纪律系统化（槽位制 + 校准数据 + 风险明示）
- 策划稿人审 gate（版面级、生成前定稿）
- 三重 QA 收敛（结构校验 + 本地渲染出图 + 多模态逐页自查）
- init 初始化模式（探测 → 选项卡 → 冒烟，幂等可重跑）
- 纯本地、无浏览器依赖、跨平台（Win/macOS/Linux）

明确不做：自动更新、字体嵌入、RTL、网页编辑器、整页图片路线、SVG→形状转换、动画/转场、SmartArt、模板库生意。

## 2. 架构原则

- **核心层自包含**：validate（精简版，~150 行标准库）、patch_fonts、渲染适配、lint 全是本项目自研代码，不硬依赖任何其他 skill。
- **官方 pptx skill = edit 模式可选增强**：检测到已安装则在 edit/restyle 的结构级操作时复用其 unpack/edit/clean 脚本；未安装则 edit 降级为仅安全替换（改文/换图/改表数据），结构级增删页提示安装官方 skill 或留 v2。
- **知识蒸馏原创化**：pptxgenjs 踩坑规则凭本项目实测复现、原创撰写进 references/，注明"受 anthropics/skills 启发"（其 pptx skill LICENSE.txt 为标准 Apache-2.0，已直读核实）；发版前复核上游 LICENSE 变更。
- **单一坐标系**（2026-12-25 画布可配置）：策划稿、SVG、pptx 全程用同一套逻辑像素，1px = 1/96in（EMU 914400/in）；默认 1280×720（16:9，宽屏 12192000×6858000 EMU）。画布由 `theme.json` 的 `canvas: {w,h}`（优先）或 `aspect` 决定（16:9 → 1280×720；16:10 → 1280×800；4:3 → 1280×960；通用规则：宽固定 1280、高 = round(1280×h/w)）。`build.mjs` 读后调 `configureCanvas` 生成 layout 与页码位置；`bento_lint.py` 以 pptx 实际 `<p:sldSz>` 为越界边界、以 `lint.json` 顶层 `canvas` 为卡片边界；`qa_raster.mjs` 用 `--canvas` 匹配 hero SVG viewBox。唯一换算函数 `pxToIn(px) = px/96` 放公共库。
- **真相源分层**：策划稿 markdown = 内容与版式的唯一真相源 → theme.json = 风格唯一真相源（冻结只读）→ 代码文件是两者的投影。
- **磁盘状态机**：全部中间产物落工作目录 `.slidesmith/<slug>/`，断会话可续，单页可重生成。

## 3. 运行时管线（create 模式七段）

### 0 启动自检
读 EXTEND.md（缺失 → 引导 init，不猜配置）。一句话报告运行模式（渲染器/字体策略/hero 策略）。**模式路由**：根据用户输入分派 create / edit / restyle。

### 1 需求调研（2026-12-25 改：参考 brainstorming 定义，逐问代替一次问齐）
**谈法**：先看材料（用户给的文档/链接/上下文先读完再问，材料答过的不问，已定的不重开）→ **一次只问一个**（一轮一个问题，顺着回答追问，不照清单念）→ **提问尽量给选项**（2026-12-25：每问配 2–4 个具体选项 + 取舍 + 推荐，少打字有思路；优先调 `AskUserQuestion` 等内置提问工具，不可用/被禁用时用编号列表 `1. xx` / `2. xx` / `其他，直接回复我` 直接发正文；开放问也附常见方向帮用户起头，欢迎自述）→ 每个问题附一句为什么问 → 每确定一块复述成理解让用户纠正（playback）。
**项目位置**：不再单独当第一问——默认 `~/Desktop/<slug>/`（或 `EXTEND.defaults.output_dir`），开头一句话告知即可；项目文件夹容纳最终 pptx 与 `.slidesmith/` 工作目录。
**要覆盖的 territory**（不是脚本，能自己判断/用户已答的跳过）：为什么讲、讲给谁、听完希望记住/做什么；场合与时长 → 页数建议；**背景轻扫（recon，2026-12-25 加，可选）**——放在弄清谁听/为什么讲之后、其余问题之前：问一句要不要先速扫公开资料，用户不熟/「你定」默认做；3–5 次搜索、只求广度（常见讨论、套路反例、权威来源、可能方向），不核原页、不放硬数字上稿，要点存 `.slidesmith/<slug>/recon.md`，不进 research.json、不上页面；扫完再用贴近领域的选项问后面的问题。必讲内容与素材；**检索强度**（snapshot / standard / deep）；风格倾向；**画面比例**（默认 16:9，可选 16:10 / 4:3 / 自定义 `宽:高`，横版通用、极端窄长会挤、竖版不建议）；**出处要求与参考页**（必问）。产出需求纪要。
**出处与参考页（每 deck 必问）**：
- 出处要求三选一：`不用`（`citation_mode: none`，不标来源）/ `普通`（`citation_mode: footer+notes`，页面自然表述脚注 + 完整引用进 notes）/ `按规范`（`citation_style: gb-t-7714 | apa | mla | chicago | custom` 公司模板；问清落点：脚注/备注/参考页）。
- 参考页（References）要不要：`EXTEND.reference_page: ask` 时问；已设 `always`/`never` 则直接沿用。
- 推荐：对外/正式 → 普通 + 参考页；内部轻分享 → 普通（参考页可选）；不检索的纯观点 deck → 不用。
- 结果写进策划稿头部（`出处要求` / `参考页`）并覆盖 EXTEND 对应字段。
**结构草图（粗版式，2026-12-25 加，检索前）**：分几块 → 每块大概几页 → 每块时长（现场讲用分钟；自读材料给预计阅读分钟并标「自读」）→ 每块标数据需求与检索挡位（不查 / snapshot / standard / deep）。一屏给用户拍板，作为检索的范围表（只查标了数据的块、按块分挡，可逐块覆盖全局默认挡位）；第 3 段正式大纲以它为基础。

### 2 检索（可选，深度挡位 2026-12-21 走查反哺新增）
`workflow.research_default`: auto（读完用户材料后，仅当缺时效/行业数据时，在需求纪要末尾一次性列出 2-3 个检索缺口请用户确认）| ask | never。
`workflow.research_depth` 管「查多深」，三挡（默认挡位；阶段 1 结构草图可逐块覆盖，检索范围以结构草图标了数据的块为准）：
- `snapshot` 快照：单轮搜索取摘要即可上稿，来源挂检索结果（默认 medium）。适合草稿、内部速览。
- `standard`（默认）：每个将上页的数字逐条 fetch 原始页面确认；同一指标多口径冲突时两个口径都记录并写明 deck 采用哪边；允许单一可信源（medium）。
- `deep` 交叉：standard 全部要求 + 每个关键数字 ≥2 独立来源交叉印证 + 来源分级（官方 > 机构 > 社区评测 > 内容农场，末级只可旁证）+ 废弃源清单落 `research.json` 的 `rejected`；confidence low 的数字降级为定性或 `[PLACEHOLDER]`。必须派 subagent。公开演讲、付费培训、对外数据承诺场景在阶段 1 主动建议本档并说明成本量级（2026-12-21 实测：40 次工具调用 / 6 分钟 / 约 16 万 subagent token）。
**检索后复盘门（2026-12-25 加）**：检索回来先对照结构骨架复盘，遇到「关键数字与既定说法冲突 / 某块没料 / 明显更好结构」任一条，停下来给用户一份变更提案（哪里变、依据哪条来源、对页数时长的影响、选项）并等确认，无冲突直接进大纲。`workflow.research_revision`: ask（默认）| auto（按更优方案改，大纲逐条标差异）| off（按原提纲，疑虑留策划稿）；内部材料同用 ask。
standard/deep 派 subagent（snapshot 可主线程），压缩为 `research.json`，每条：`{id, source(机构/作者), title?, site?, url?, date, accessed?, 关键数据, 口径, confidence, corroboratedBy?}`（2026-12-25 补 title/site/accessed 供参考页著录）。`citation_style` 为规范档时补齐该规范要的著录字段（GB/T 7714 要文献类型标识 + 引用日期；APA 要作者/年份/标题/来源）；参考页只列被正文 `[SRC]` 引用过的条目。
阶段 1 必须问清检索强度挡位（2026-12-25：三挡各写清换来什么与成本、给推荐；EXTEND 已设默认且用户无异议才一句带过）。

### 3 金字塔大纲
结论先行/以上统下/归类分组/逻辑递进。产出：封面+目录+分部+逐页标题+结尾页+（启用参考页时）参考页。页数在此对齐。

### 4 策划稿（唯一硬人审 gate）

**时长预算**（有时长需求的 deck 必做）：阶段 1 采集目标时长 → 按页型配速
（章节页 ≈0.5min、内容页 2-4min、封面 1min）→ 摘要表加「时长」列 + 分部小计 +
总合计对照目标（含 Q&A 缓冲）；超/欠 10% 以上必须在策划稿层面调整页数或详略。
每页一张便利贴：核心信息、Bento 布局选择、逐卡片内容与图表类型、素材需求、数据标签（`[SRC:id]`/`[CALC]`/`[PLACEHOLDER]`）、页类型（native|hero）、speaker notes 要点。
呈现：**双层视图**——顶部全盘摘要表（页码|核心断言|类型|素材来源|占位符预警），正文按章分组、每页 ≤8 行。>12 页按章分批审。
**数据纪律**：无出处数字禁上 slide，未定数据留 `[PLACEHOLDER]`（`workflow.allow_placeholder: false` 时阻断交付）。素材缺口在此暴露（四级瀑布提前声明），不在生成中途卡壳。
**参考页**（启用时，2026-12-25 新增）：同样走便利贴，`layout: stack`，每页 8–10 条、超了自动续页；由 `research.json` 生成（普通档按「[序号] 机构或作者. 标题. 出处, 日期. URL」、按正文首次引用顺序（简化通用式，接近 APA/Chicago 网页条目，不属任何正式标准；要正式标准选规范档）；规范档按所选规范著录排序）；`[SRC:id]` 追踪标签不印上页；著录样例先在策划稿给人确认一次。卡片坐标按所选画布设计 px 写进 `lint.json`（顶层写 `canvas: {w,h}`）。
**没定稿不写一行生成代码。**

### 5 设计执行
- theme 先行：配色/字体/母版布局写入 theme.json（冻结）；`canvas: {w,h}` 按调研选的比例写入（缺省 1280×720）。
- **素材四级瀑布**：用户素材 → 生图 hook（`assets.image_gen_hook`，探测到才提供）→ 图标/图表（`lucide-static` + 原生 chart）→ 纯 Bento 矢量卡片（兜底，永远可用）。**绝不编造图片路径。**
- **native 页**：pptxgenjs 直写原生元素。Bento 卡片=圆角矩形+阴影；图表只用基础类型（bar/line/pie 等，WPS 防线）；无原生类型的图（Sankey 等）走图片。
- **参考页**（2026-12-25）：章节模块从 `../research.json` 读条目生成（Node 22 `import research from '../research.json' with { type: 'json' }`），编号连续、标题/URL 按宽度断行、超出一页自动续页。
- **hero 页**：无字 SVG（明令禁 `<text>`/`<tspan>`，栅格前硬拦截；viewBox 匹配画布，`qa_raster.mjs --canvas`）→ resvg 栅格 2x PNG（压缩出口：调色板 PNG 或无透明底 85% JPG，单图 ≤800KB，整包 >15MB 告警）→ addImage 整页底图 → 原生文本框按策划稿坐标叠字。
- **模块契约**：单入口 `build.mjs`；`theme.mjs` Object.freeze 只读注入；章节模块 `chapters/chXX.mjs` 纯函数导出 `buildChapter(pres, ctx)`；页眉/页脚/页码由 build.mjs 统一注入（章节模块禁止自绘）；合包前静态门禁硬拦截 `new PptxGenJS`、`defineSlideMaster`、裸 hex 色值、未声明图片路径。
- **行距纪律**：混排段落显式固定磅值行距（字号×1.4），文本框预留 12-15% 高度余量。

### 6 QA 三重门（顺序执行，双轨指标）
- **a. 结构校验**（自研 validate 精简版：zip/XML/rels/contentTypes）：不过 → 回改生成代码，不出文件。
- **b. 渲染出图**：`runtime.render_engine`: office_com（Windows PowerShell COM / macOS osascript，detect 实测 10s 探针）| soffice（`-env:UserInstallation` 隔离 profile，整本转 PDF 再拆图，60s 硬超时）| none（显式降级提示"未过视觉预检"）。
- **c. 视觉自查 + 几何 lint**：多模态 subagent 按 4 页/批逐页查，只判 **溢出/重叠/残缺/越界/跨页风格一致性**，豁免阴影渐变图表失真；`bento_lint.py` 只做确定性硬断言（卡片重叠、越界、最小字号、负宽高；越界边界读 pptx 实际 `<p:sldSz>`，卡片边界取 `lint.json` 的 `canvas`）——文字溢出归视觉轨。启用参考页时加查：编号连续、条目与正文引用对得上、长标题/URL 换行不溢出。问题页定位重生成，只重跑问题页模块、只复查变更页。
- **熔断折返**：同页同错 2 轮不收敛 → 熔断，生成最小结构修正提案（拆页/删词/换版式/标 WAIVED_METRIC_DRIFT 保留），**整轮汇总一张决策表，单次打断用户**；确认后修改不占额度，独立验真仅 1 次。QA 无权静默修改策划稿定稿内容。
- BLOCKER（重叠/越界/裁切）永不豁免；compat 字体模式下 <15% 贴边/尾字溢出为 WARN 不触发重生成。

### 7 交付
输出路径 + 逐页 QA 结论（含参考页）+ 字体风险行 + SVG 源文件留档。工作目录保留声明（单页修改依赖它）。后续修改路由进 edit/restyle。

## 4. edit / restyle 模式

- **edit**：读用户改过的 pptx → 与策划稿 diff 对账（列出用户改动清单给人确认）→ 小改走 OOXML 安全替换（直接改用户文件，只动目标页）；大改（重设计某页）先把手改内容回同步进策划稿（diff 确认）再单页重生成、OOXML 写回用户文件。**用户文件永远优先，绝不静默覆盖。**
- **restyle**：slide_text 类提取现有 deck 内容 → 进 create 管线（阶段 3 起）。
- 入口判断在阶段 0；用户给公司模板 → 以模板为基底（theme 从模板提取）。

## 5. 字体系统（槽位制）

- OOXML 每 run 三槽：latin / ea / cs。中英混排天然分流。**pptxgenjs 只写 latin 槽**（已实证），故 `patch_fonts.py` 后处理必须覆盖 `slides/*.xml`、`theme1.xml`、**`charts/*.xml`**（漏图表 XML 会中文回退宋体）。
- 双路（CJK deck）：
  - `fidelity` 保真路：思源黑体同源双端装（Noto Sans CJK 同度量），QA 即真渲染；接收方未装会回退，交付附手动嵌入指引。
  - `compat` 兼容路：ea=微软雅黑 + `compat_slack_ratio: 0.15`；QA 降级 advisory（行高差最高 15-25%），每次生成前横幅提醒。
- Latin deck：官方 safe-font 清单（Arial/Calibri/Cambria/Times/Courier/Bookman/Century Schoolbook）；Linux 渲染由 Liberation/Carlito 度量等宽兜底，零安装零 slack。
- 日/韩 deck：Noto Sans CJK JP/KR 变体，系数共用。
- 字族名陷阱：思源黑体跨 OS 家族名混乱（Source Han Sans SC / 思源黑体 / Noto Sans CJK SC），`detect.py` 实测记录本机真实 family name 并**拒绝可变字体**（VF 在 LO/旧 Office 支持差，装静态版）。
- 运行时防静默降级：每次生成前核对所选字体仍在本机（fc-list/注册表/system_profiler），缺失即停、重选。
- 字体嵌入 v1 不支持（pptxgenjs 无此能力），文档给手动嵌入指引。

## 6. init 流程（幂等，分步落盘可续）

1. 环境探测 `detect.py`：运行时 skills 目录、node/bun + pptxgenjs 可用性、@resvg/resvg-js、渲染器三通道实测探针（COM 10s / osascript / soffice）、poppler、字体库（fc-list/注册表/system_profiler）、可选生图 hook。
2. 字体选项卡（探测结果实时填入，三选一：保真/兼容/自定义，风险明示三处落点：选项卡、交付摘要、生成前横幅）。
3. 依赖补齐：缺什么给安装命令，当场装或跳过；官方 pptx skill 探测→记录来源（marketplace/manual/none），不强装。
4. 冒烟测试：1 页最小 pptx 走 validate → render 全链路；**EXTEND.md 写 `.tmp` → 冒烟通过 → 原子替换**，`init_status: ready`；中断可 `--resume`。
5. 重跑即更新检查：EXTEND.md 永不覆盖（只加字段）；报告上游官方 skill 版本漂移（仅提示）。

## 7. EXTEND.md schema v1

```yaml
schema_version: 1
init_status: pending            # pending | partial | ready
verified_at: null

runtime:
  render_engine: "auto"         # auto | office_com | osascript | soffice | none
  render_resolved: null         # init 探针实测结果
  soffice_bin: null
  svg_rasterizer: "resvg"       # resvg | none
  official_pptx_skill: null     # {source: marketplace|manual, revision} | null

fonts:
  cjk_mode: "fidelity"          # fidelity | compat
  latin_slot: "Carlito"
  ea_slot: null                 # detect 实测静态字族名
  ea_ja_slot: "Noto Sans JP"
  ea_ko_slot: "Noto Sans KR"
  strict_font_check: true
  compat_slack_ratio: 0.15

workflow:
  research_default: "auto"      # auto | ask | never
  research_depth: "standard"    # snapshot | standard | deep（2026-12-21 走查反哺新增）
  qa_max_fix_rounds: 2
  qa_batch_size: 4
  citation_mode: "footer+notes" # footer+notes | notes | none（普通= footer+notes；不用= none）
  citation_style: "plain"       # plain | gb-t-7714 | apa | mla | chicago | custom（每 deck 调研时覆盖）
  reference_page: "ask"         # ask（调研时问用户）| always | never
  research_revision: "ask"      # ask | auto | off（检索后复盘门：停下来问 / 照更优方案改并标差异 / 按原提纲）
  speaker_notes: "full"         # full | citations_only | none
  allow_placeholder: false

defaults:
  language: null                # zh | ja | ko | en | ...
  aspect: "16:9"                # 16:9 | 16:10 | 4:3 | "<宽:高>"；画布宽 1280，高=round(1280*h/w)
  output_dir: null

delivery: "path"                # open | path | dir（open 失败静默降级 path）
assets:
  icon_pack: "lucide-static"
  image_gen_hook: null          # 宿主生图 skill 名，探测到才填
  fallback_visual: "bento"      # bento | typography | svg_diagram

meta:
  init_at: null
```

规则：schema_version 只增不改义；破坏性变更必须 CHANGELOG 附迁移说明；更新 = 重拷目录 + 重跑 init，EXTEND.md 永不覆盖。

## 8. 版本与更新

frontmatter `version:` semver + git tag + CHANGELOG（Keep a Changelog）。更新人发起两段式：agent 给 diff 与影响 → 用户拍板 → 应用 → 重跑 init 冒烟。无自动更新（若上 plugin 市场则由市场机制承担）。

## 9. 脚本清单

| 脚本 | 语言 | 职责 |
|---|---|---|
| `scripts/validate_lite.py` | Python 标准库 | zip/XML/rels/contentTypes 结构校验，错误名带修法 |
| `scripts/patch_fonts.py` | Python 标准库 | 生成后覆写 slides/theme/charts 的 `<a:latin>`/`<a:ea>` |
| `scripts/detect.py` | Python | init 探测，输出 JSON 报告（含渲染器探针、字体 family 实测） |
| `scripts/render.py` | Python | QA 渲染适配层：COM（调 powershell/osascript 子进程）| soffice；PDF 拆图调 poppler |
| `scripts/bento_lint.py` | Python + python-pptx(可选) | 确定性几何断言：重叠/越界/最小字号/负宽高/底图铺满；越界取 pptx sldSz，卡片取 manifest.canvas |
| `scripts/qa_raster.mjs` | Node | hero SVG 栅格（resvg-js）：viewBox 校验（`--canvas WxH`，默认 1280×720）、`<text>` 硬拦截、2x、压缩出口 |
| `lib/coords.mjs` | Node | pxToIn 唯一换算 + 布局常量 + `configureCanvas` / `aspectToCanvas` 画布配置 |
| 官方 skill 借用（可选） | — | edit 结构级操作复用其 unpack/edit/clean/slide_text |

## 10. 上下文与分工

- 主会话：0/1/3/4/7（交互密集段）+ 熔断决策表。
- Subagent：2 检索压缩 research.json；5 按章写章节模块（并行写文件，执行串行）；6 按 4 页/批视觉自查出 qa.json。
- 20-30 页 deck 全程不爆主会话上下文。

## 11. 已知限制（文档如实声明）

字体嵌入不支持 / RTL 不支持 / WPS 未经渲染验证（规则级兼容+三防线）/ 动画转场 SmartArt 不做 / LibreOffice 渲染与 Office 存在特效级差异（QA 豁免特效失真，重要 deck 建议真 Office 复核）。

## 12. 里程碑

M0 仓库骨架 → **M1 垂直切片**：3 页（1 hero + 1 native Bento + 1 chart）跑通 init→build→patch_fonts→validate→render→bento_lint 全链路 → M2 完整七段管线 + SKILL.md 定稿 → M3 init 完善 + 三平台探测 → M4 edit/restyle → M5 发布（README 双语/AGENTS/marketplace.json/CHANGELOG）。
