# AGENTS.md — AI agent 安装手册（中文版）

你在替人类安装 slidesmith-ppt-gen 技能。按顺序执行；前置条件不满足或遇到标注"要问"的选择时，停下来问人。[English](AGENTS.md)

## 前置条件（动手前先查）

1. 有 skills 目录的 agent 运行时（Claude Code：`~/.claude/skills/`；其他运行时用等价目录）。不明确就问人。
2. Node.js ≥ 20 或 Bun——构建 deck 时需要（`node --version`）。
3. Python 3 ≥ 3.10——脚本纯标准库（`python3 --version`）。
4. 可选但推荐（视觉 QA）：LibreOffice + poppler（`soffice`、`pdftoppm`），或 Windows/macOS 上的 Microsoft Office。
5. 可选（CJK 保真 QA 路）：Noto Sans CJK / 思源黑体字体。

## 安装

1. 获取仓库（git clone 或下载 tarball）。
2. 把 `skill/slidesmith-ppt-gen/` **整个目录**拷进 skills 目录，目录名保持 `slidesmith-ppt-gen` 不变。
3. 技能目录内除 `EXTEND.md`（init 生成）外不要改任何文件；`EXTEND.md.example` 保持原样。

## Init（首次使用前必须）

告知人你要跑 init、会检查什么。然后在技能目录：

```bash
python3 scripts/detect.py          # 环境探测（JSON 报告）
```

带人过一遍选项，风险必须明示：

- **QA 渲染器**：office COM（真 PowerPoint 预览）/ LibreOffice（近似预览）/ none（跳过视觉 QA——当面说出这是风险）。推荐以探针实测结果为准。
- **字体方案**（CJK deck）：保真路（双端思源黑体，预览可信）vs 兼容路（微软雅黑，预览近似）。缺字体给安装命令；人选。
- 把选择写进 `EXTEND.md`（以 `EXTEND.md.example` 为底）。

宣布成功前先冒烟：构建演示 deck 并跑全链路——

```bash
cd scripts && npm install pptxgenjs --no-audit --no-fund
node build.mjs --deck ../../tests/fixtures/deck-demo --out /tmp/sspg-smoke.pptx
python3 patch_fonts.py /tmp/sspg-smoke.pptx --latin <latin> --ea "<ea 字族名>"
python3 validate_lite.py /tmp/sspg-smoke.pptx
python3 render.py /tmp/sspg-smoke.pptx --outdir /tmp/sspg-smoke-thumbs   # renderer != none 时
```

全部通过才算装好。汇报：渲染器、字体方案、冒烟结果。

## 更新（人发起，diff 先行）

不许自作主张更新。人要求更新时：

1. 拉新版本；给人看已装版本到目标 tag 的 CHANGELOG 差异和 `skill/` 的 `git diff` 摘要。
2. 指出涉及 `EXTEND.md` schema 的变更（政策是只加字段；版本说明里写了破坏性变更要标红）。
3. 人批准后才应用；应用后重跑 init 的冒烟测试。

## 卸载

删技能目录即可。删之前问人 `EXTEND.md`（本机配置）要不要保留。
