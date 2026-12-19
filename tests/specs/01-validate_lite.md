# 任务 1：实现 `skill/slidesmith-ppt-gen/scripts/validate_lite.py`

先读 `docs/design-v2.md`（§3 QA 门 a、§9 脚本清单）和 `CLAUDE.md`，再动手。

## 目标
自研的 pptx 结构校验器（QA 第一道门）。zip/XML/关系引用层面抓"PowerPoint 打不开/报损坏"类硬伤。**只用 Python 标准库**（zipfile / xml.etree.ElementTree / re / argparse / unittest）——只解析不回写。

## 必查项与稳定错误码
| 码 | 检查 |
|---|---|
| E_ZIP | 文件能以 zip 打开、central directory 完整 |
| E_CT | `[Content_Types].xml` 存在、可解析、声明了 presentation 主部件 |
| E_PRES | `ppt/presentation.xml` 存在、可解析 |
| E_SLIDE_XML | `ppt/slides/slideN.xml` 全部可解析为 XML |
| E_SLIDE_ORPHAN | slides 目录里的 slideN 与 presentation.xml <p:sldIdLst> 数量一致 |
| E_REL_MISSING | slide 里引用的每个 r:embed / r:id 在对应 ppt/slides/_rels/slideN.xml.rels 中有 Relationship |
| E_REL_TARGET | 每个 Relationship 的 Target 文件在 zip 内真实存在（相对 ppt/slides/ 解析） |
| E_CHART | 引用的 chart part 存在且可解析 |
| E_EXT | shape 的 ext cx/cy 不得为 0 或负数（越界不管，那是 bento_lint 的事） |

## CLI 契约
- `python3 validate_lite.py deck.pptx`：逐条打印 `FAIL <code>: 详情 → 修法提示`；全过打印 `PASS n checks`
- `--quiet`：只在失败时有输出
- 退出码：0 全过 / 1 有 FAIL / 2 用法错误

## 测试
`tests/test_validate_lite.py`，unittest 风格（零第三方依赖）。fixture 在测试内程序化构造（zipfile 手写最小 XML 串），不需要 pptxgenjs：一个合法最小 pptx（presentation + 1 slide + rels + contentTypes）+ 每个错误码各一个破坏版。`python3 -m unittest tests.test_validate_lite -v` 必须全绿。

## 交付要求
- 错误提示面向 agent 修复（每条 FAIL 附一句"怎么修"）
- 单文件 ≤300 行（不含测试）
- 完成后：跑通测试并把最终测试输出贴在报告里；不得 git commit（由主会话做）
