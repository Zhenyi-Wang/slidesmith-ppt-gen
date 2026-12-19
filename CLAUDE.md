# slidesmith-ppt-gen 开发守则

面向本仓库的开发者与 agent。设计真相源在 `docs/design-v2.md`，改设计先改它。

## 协议与合规红线

- 本项目 Apache-2.0。受 anthropics/skills（pptx skill）启发蒸馏的规则必须原创撰写、注明出处，不摘搬原文；发版前复核上游 LICENSE（当前为标准 Apache-2.0）。
- 不内置任何第三方闭源资源；生成的 deck 不得包含编造的数据与图片路径（数据标签纪律见设计文档 §4）。

## 公开卫生红线（发布物里禁止出现）

- 任何私有基础设施：内网主机名、个人路径、特定虚拟机方案、内部工具链名称
- 平台差异只允许出现在 `detect.py` / `render.py` / 文档的适配层小节，主流程零平台分支
- 文档主体英文（README.md），中文版 README-CN.md 同构镜像

## 工程守则

- 设计变更：先改 `docs/design-v2.md` 并注明日期，再动代码；SKILL.md 是运行时蒸馏，不承载设计决策
- 坐标：全项目只允许 `lib/coords.mjs` 的 `pxToIn`；任何 13.33 硬编码都是 bug（必须 1280/96）
- `theme.mjs` 冻结只读；章节模块禁止 `new PptxGenJS` / `defineSlideMaster` / 裸 hex / 自绘页眉页码（静态门禁会拦）
- `patch_fonts.py` 必须覆盖 slides + theme + charts 三处 XML，漏 charts 会被 WPS 回退宋体
- EXTEND.md schema 只加字段不改义；`init` 冒烟不过不落盘（原子写）
- Python 工具用 uv 管依赖；validate_lite 禁止第三方依赖（标准库 only）
- 提交：Conventional Commits，按功能点分次；提交信息不提任何 AI 工具

## 测试纪律

- 每个脚本有单测（tests/）；M1 垂直切片全链路冒烟是合入前提
- agy 交付的代码：结论必须实测复验，不允许"它说能跑"就算过
- 渲染 QA 相关测试在本机（Linux/soffice 路径）为主，COM/osascript 路径用探针跳过逻辑覆盖

## 双语纪律（2026-12-19 用户定）

- 提交信息双语：subject 中文 + 英文对照，`type: 中文描述 / English description`
- 代码注释双语：模块头 docstring 与关键契约注释中英对照；行内琐碎注释从简（中文），避免噪音
- 文档双语：README.md / README-CN.md、AGENTS.md / AGENTS-CN.md 成对镜像；references/ 面向 agent 的规范以英文为主、关键结论双语
