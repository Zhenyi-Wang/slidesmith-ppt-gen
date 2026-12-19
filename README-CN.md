# slidesmith-ppt-gen

把一个主题变成**原生可编辑 .pptx** 的 agent 技能——策划先行、字体纪律、自带质检。
跑在你的 CLI agent（Claude Code 及兼容运行时）里，全本地，无浏览器、无云端。

[English](README.md)

## 让你的 agent 安装

把这段粘给你的 AI agent：

> 从 https://github.com/Zhenyi-Wang/slidesmith-ppt-gen 把 slidesmith-ppt-gen
> 技能装进我的 agent skills 目录，按 AGENTS.md 执行。先检查前置条件；缺什么
> （Node 20+、Python 3、skills 目录）先停下来问我。装完跑一次 init，汇报检测
> 到的 QA 渲染器和字体方案。

## 你会得到什么

- **先策划后生成**——agent 先像顾问一样问清需求、检索资料、出金字塔大纲，然后给你一版逐页策划板（便利贴墙）人审。你不定稿，一行代码都不生成。
- **原生输出**——文本框、卡片、图表都是真正的 PowerPoint 对象，交付后随便改字换数，不用重新生成。展示页用无字 SVG 底图 + 原生文字叠加。
- **中文字体纪律**——latin/ea 槽位补丁覆盖每个 run、主题和图表 XML，行距系数经校准。QA 预览看到的就是 PowerPoint 渲染的。
- **三重质检**——结构校验 → 本地渲染出图（Office COM / LibreOffice）→ 多模态逐页目检，外加确定性几何 lint。两轮修不掉的问题会以一张决策表回到你面前，绝不无限重试。
- **init 模式**——一条命令探测环境、给出带风险标注的字体/渲染器选项、跑端到端冒烟。

## 用法

直接对 agent 说：

- "用 slidesmith 做一份 8 页的 Dify 产品介绍，受众是高校信息中心"
- "基于 .slidesmith/xxx/ 的策划稿把第 5 页的数字换成 Q3 实际值"
- "把这个 deck 的第 2 页重新设计"（edit 模式，保留你手改过的内容）

选项都在 `EXTEND.md`（init 生成）：QA 渲染器、字体方案、检索策略、输出默认值——每台机器各管各的，每个选择都归你。

## 环境要求

| | 必须 | 可选 |
|---|---|---|
| Node.js ≥ 20（或 Bun） | ✔ 构建需要（pptxgenjs） | |
| Python 3 ≥ 3.10 | ✔ 脚本纯标准库 | |
| LibreOffice + poppler | | Linux 视觉 QA（推荐） |
| Microsoft Office | | Windows/macOS COM 视觉 QA |
| Noto Sans CJK / 思源黑体 | | CJK 保真 QA 路 |

## 已知限制（如实清单）

不支持字体嵌入（附手动嵌入指引）· 不支持 RTL · WPS 为规则级兼容（验图以 Office/LibreOffice 为准）· 无动画/转场/SmartArt。

## 架构

```
planning.md (人审真相源) ─┐
theme.json (冻结风格源)  ─┼─► build.mjs ─► patch_fonts.py ─► validate_lite.py
chapters/chNN.mjs ───────┘        │                                │
                                  ▼                                ▼
                          resvg (hero 底图)                  render.py (PNG)
                                                                   │
                                              bento_lint.py + 多模态逐页检查 ◄┘
```

设计决策与依据：[docs/design-v2.md](docs/design-v2.md)

## 致谢

方法论受 linux.do PPT-Agent 帖（策划先行管线、Bento 卡片布局）与
[anthropics/skills](https://github.com/anthropics/skills) pptx skill
工程实践（Apache-2.0）启发。本仓库全部代码为原创。

## 协议

Apache-2.0 —— 见 [LICENSE](LICENSE)。
