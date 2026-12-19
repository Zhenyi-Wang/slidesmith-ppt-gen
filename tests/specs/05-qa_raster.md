# 任务 5：实现 `skill/slidesmith-ppt-gen/scripts/qa_raster.mjs`

先读 `docs/design-v2.md` §3 阶段 5（hero 页）与 §9、`CLAUDE.md`。

## 目标
hero 页底图栅格化器：无字 SVG → 2x PNG。Node ESM，栅格用 `@resvg/resvg-js`（预编译二进制，先 `npm install @resvg/resvg-js` 装上）。

## CLI 契约
```
node qa_raster.mjs --svg hero.svg --out hero-bg.png [--scale 2]
```
- viewBox 校验：必须是 `0 0 1280 720`，否则退出码 2 报错（坐标契约，见 lib/coords.mjs 注释）
- **文字硬拦截**：SVG 源里出现 `<text` 或 `<tspan` 直接拒绝（退出码 3，提示"底图禁字，文字用原生文本框叠加"）
- 成功：输出 PNG + stdout JSON `{"w":2560,"h":1440,"bytes":12345}`；bytes > 800000 时 stderr 打 WARN（压缩策略 M2 落地，v1 只预警）
- 退出码：0 成功 / 2 viewBox 错 / 3 含文字 / 1 其他失败

## 测试 `tests/test_qa_raster.mjs`
用 node 内置 test runner（`node --test tests/`）：fixture 用内联 SVG 字符串写临时文件：
- 合法 SVG → 成功，断言 JSON 尺寸 2560×1440
- 含 `<text>` → 退出码 3
- viewBox 错 → 退出码 2
- resvg-js 未安装时测试 SKIP（import 失败转 skip，不 fail）
package.json scripts 加 `"test": "node --test ../../tests/"`（相对 scripts 目录）。

## 交付要求
- ≤150 行；禁止 git commit；跑 `npm install @resvg/resvg-js` 后实弹跑通三个用例，贴输出
