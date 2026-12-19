# 任务 3：实现 `skill/slidesmith-ppt-gen/scripts/render.py`

先读 `docs/design-v2.md` §3 QA 门 b 和 §6、`CLAUDE.md`。参考已有 validate_lite.py / patch_fonts.py 的风格与测试组织。

## 目标
QA 渲染适配层：把 deck.pptx 渲染成逐页 PNG。M1 实现 soffice 通道 + 引擎路由骨架；COM/osascript 通道给出探针与明确的"未实现"错误。

## 引擎路由
`--engine auto|office_com|osascript|soffice|none`（默认 auto）
- auto：sys.platform 判断——win32 先探 office_com（PowerShell COM 可用性探针，10s 超时，子进程跑一段最小导出脚本），失败回 soffice；darwin 探 osascript（10s 超时）；linux 直接 soffice。探针失败且无 soffice → 按显式降级处理（见 none）
- office_com / osascript：M1 实现"探针 + 调用时抛 RuntimeError('engine scheduled for M3')"；探针本身要真实实现（Windows 下 powershell -c New-Object -ComObject PowerPoint.Application 试开试关；darwin 下 osascript -e 尝试 tell application "Microsoft PowerPoint"）
- soffice：完整实现（见下）
- none：不渲染，打印 JSON `{"engine": "none", "warning": "visual QA skipped (renderer=none)"}`，退出码 0

## soffice 通道（Linux M1 主路径）
1. `soffice --headless -env:UserInstallation=file:///tmp/sspg-lo-<pid> --convert-to pdf --outdir <tmpdir> deck.pptx`，60s 硬超时；首次运行慢，超时后重试一次（共两次机会）
2. 成功后 `pdftoppm -png -r 96 <pdf> <outdir>/page` 生成 page-01.png…（二进制名探测：pdftoppm）
3. 页数交叉校验：PDF 页数必须等于 pptx slide 数（用 pdfinfo 或 pdftoppm 产物计数），不符 → 硬错误（渲染丢页）
4. soffice 进程必须 `--headless`；不得污染用户已有 LibreOffice profile（-env 隔离就是为此）

## 输出契约
stdout 末行打印 JSON：`{"engine": "...", "pages": N, "files": ["page-01.png", ...], "seconds": 12.3}`；中间过程日志走 stderr。退出码：0 成功 / 1 渲染失败 / 2 用法错误 / 3 引擎不可用。

## 测试 `tests/test_render.py`
- unittest；fixture 复用 tests 里已有的最小 pptx 构造器（从 test_validate_lite 导入或抽公共 helper）
- 本机有 soffice + pdftoppm 时（shutil.which 探测）：真实跑一遍完整通道，断言 PNG 产物数量 == slide 数
- 引擎路由逻辑用假二进制测：临时目录里放一个假的 `soffice` shell 脚本（touch 一个 pdf + 假 pdftoppm 生成单色 PNG），PATH 注入后断言编排逻辑/JSON/退出码——真实 soffice 不在场也能测
- 探针函数：office_com/osascript 在非对应平台直接返回不可用
`python3 -m unittest tests.test_render -v` 全绿。

## 交付要求
- ≤300 行；stderr 日志带时间戳；禁止 git commit
- 跑通测试贴最终输出；报告里说明：本机 soffice/pdftoppm 实测是否通过、假二进制路由测试覆盖了哪些分支
