# Bento Layout Vocabulary / 便当网格布局词汇表

Constrained layout language for content slides. Vocabulary is deliberately
limited: AI follows explicit primitives far more reliably than free-form
design (see design-v2.md §3 stage 4). / 面向内容页的受限布局语言。词汇刻意有限：
给 AI 布局原语远比自由发挥稳（设计文档 §3 阶段 4 的依据）。

All geometry is expressed in the 1280×720 design-pixel space; margins and gaps
come from `coords.mjs` SPACE tokens (page=64, card=24 inner padding, gap=20).
/ 所有几何用 1280×720 设计像素表达；边距与间隙来自 coords.mjs 的 SPACE 令牌。

| id | plan | use for / 适用 |
|----|------|----------------|
| `single-focus` | one card 1152×464 centered, optional title row above | single strong statement, one big chart |
| `two-col` | 2 cards 566×464 | comparison, before/after, text+image |
| `two-asym` | wide 752×464 + narrow 380×464 | main content + supporting stats |
| `three-col` | 3 cards 370×464 | parallel options, three pillars |
| `hero-top` | wide 1152×180 + 3× 370×280 below | claim + three supports (demo ch02) |
| `mixed` | free composition of 2-6 rectangles; must not overlap, must stay in bounds | everything else — highest freedom |
| `stack` | 3-4 full-width rows 1152×h | steps, timeline, ranked list |

Rules / 规则:
- Title row (optional): x=64 y=48 h≤56. / 标题行（可选）固定位置。
- Minimum card size 240×120 px; minimum font 12pt (bento_lint enforces). / 最小卡片与字号。
- Cards are `roundRect` + theme shadow; body text is a separate native text box
  (independent line metrics). / 卡片与正文分离，行距独立可控。
- Every card's content must map to a planning-draft entry before generation. / 生成前每卡内容必须能在策划稿对上。
