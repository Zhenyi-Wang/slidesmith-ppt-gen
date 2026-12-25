# Planning Board Template / 策划稿模板

The planning board is the ONLY content & layout truth source (设计文档 §3-4).
Nothing generates until the human approves it. / 策划稿是内容与版式的唯一真相源，人审定稿前不生成。

## Top summary table / 顶部全盘摘要表（30 秒扫全局）

```markdown
| # | page title | type | layout | assets | data | risk | time |
|---|-----------|------|--------|--------|------|------|
| 1 | 封面 | hero | full-bleed | svg-bg | — | — | 1min |
| 2 | 为什么是原生元素 | native | hero-top | none | — | — |
| 5 | 市场规模 | native | single-focus | user@q3.png | 2×[PLACEHOLDER] | ⚠ 数据未定 | 3min |
```

## Per-page sticky note / 逐页便利贴（每页 ≤8 行正文）

```markdown
### P3 · 市场规模          ← 页标题（= slide 标题）
- type: native             ← native | hero
- layout: single-focus     ← 见 bento-layouts.md 词汇表
- cards:                   ← 卡片清单，坐标用本 deck 画布的设计 px（默认 1280×720，已在 lint.json 顶层写 canvas）
  - main(x=64,y=128,w=1152,h=464): 增长曲线 · 原生 line chart · [SRC:mkt-2026]
- notes: 引用口径与讲稿要点落 speaker notes
```

## Reference page sticky note / 参考页便利贴（调研时用户选了「要参考页」才写）

```markdown
### P13 · 参考资料（References）
- type: native             ← 由 research.json 生成，不写 [SRC:id] 追踪标签
- layout: stack            ← 每页 8–10 条，超了自动续页（P13a、P13b…）
- cards:
  - rows(x=64,y=144,w=1152,h=105 each): 条目列表 · 著录格式按 deck 头部「出处要求」（普通=编号. 机构/作者. 标题. 出处, 日期. URL（简化通用式，非正式标准）；规范档按 GB/T 7714 / APA 等）
- 排序: 普通档按正文首次引用顺序；规范档按所选规范
- notes: 著录样例先在策划稿里给人确认一次
```

## Time budget / 时长预算（有时长需求的 deck 必做）

Stage 1 captures target minutes; stage 4 assigns per-page minutes (section
pages ~0.5min, content 2-4min, cover 1min) with section subtotals and a
grand total vs target including Q&A buffer. Off by >10% → fix page count or
depth at the planning layer, not while presenting. / 阶段 1 采集目标时长，
阶段 4 逐页配速+分部小计+总对照（含 Q&A 缓冲），偏差 >10% 在策划层调页数详略。

## Hard rules / 硬规则

- Every card rect goes into `lint.json` (bento_lint manifest) verbatim, with top-level `"canvas": {"w": W, "h": H}` matching `theme.json`. / 卡片矩形逐字进 lint manifest，顶层写与 theme.json 一致的 canvas。
- Every number carries a tag: `[SRC:id]` / `[CALC]` / `[PLACEHOLDER]`. / 数字必须带标签。
- Asset gaps are declared HERE, not discovered mid-build. / 素材缺口在这里暴露。
- Hero pages: background SVG must be textless; text lives in native boxes. / hero 底图禁字。
- >12 pages: review chapter by chapter, but the summary table always covers all. / 长 deck 分章审。
