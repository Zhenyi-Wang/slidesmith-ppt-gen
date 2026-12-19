# 任务 4：实现 `skill/slidesmith-ppt-gen/scripts/bento_lint.py`

先读 `docs/design-v2.md` §3 QA 门 c、`skill/slidesmith-ppt-gen/references/bento-layouts.md`、`CLAUDE.md`。风格与测试组织参考 validate_lite.py / test_validate_lite.py。

## 定位（边界要严）
QA 门 c 的程序化轨道：**只做确定性几何断言**。文字溢出/美观归渲染视觉轨（多模态），本脚本绝不猜排版。纯标准库（zipfile + ElementTree 只读解析）。

## 检查项与错误码
| 码 | 检查 | 条件 |
|---|---|---|
| S_BOUNDS | 每个 `p:sp`/`p:pic`/`p:graphicFrame`/`p:cxnSp` 的 `p:spPr/a:xfrm` 完全在画布内：off ≥ 0 且 off+ext ≤ 12192000×6858000 EMU，容差 0 | 总是 |
| F_MINFONT | slides 里所有 `a:rPr`/`a:defRPr` 的 `sz` ≥ 1200（12pt，百分之一磅单位）；`a:endParaRPr` 跳过 | 总是 |
| P_COUNT | slide 数与 manifest 声明的 pages 数一致 | 有 manifest 时 |
| C_BOUNDS | manifest 声明的每张卡片矩形在设计空间 1280×720 内（px） | 有 manifest 时 |
| C_OVERLAP | manifest 同页卡片矩形两两相交面积 > 1px² 即报 | 有 manifest 时 |

## manifest（策划稿坐标的机器可读投影）
`--manifest lint.json`：
```json
{ "pages": 3,
  "cards": { "1": [{"id":"hero-bg","x":0,"y":0,"w":1280,"h":720}],
             "2": [{"id":"card-top","x":64,"y":128,"w":1152,"h":180}, ...] } }
```
无 manifest 时只跑 S_BOUNDS / F_MINFONT。

## 输出
- 人读：`FAIL <code>: 详情 → 修法提示`（对齐 validate_lite 风格）；全过 `PASS n checks`
- `--json`：`{"issues": [{"code","page","detail"}], "passed": bool}` 供 qa.json 汇总
- 退出码 0/1/2，`--quiet` 同 validate_lite 语义

## 测试 `tests/test_bento_lint.py`
unittest、fixture 程序化构造：
- 越界（off 负值 / off+ext 超画布）各一例；F_MINFONT sz=900 一例、sz 缺失跳过不报
- manifest：卡片越界、两卡相交、正常通过，三例
- `--json` 结构断言
`python3 -m unittest tests.test_bento_lint -v` 全绿。

## 交付要求
- ≤260 行；禁止 git commit；跑通测试贴最终输出
- 报告说明：F_MINFONT 对 chart XML 内字体是否覆盖（M1 不覆盖，说明理由即可）

---
## 验收偏差记录（2026-12-19 主会话裁定，已实施）
1. F_MINFONT 范围收窄：只查 run 级 `a:r/a:fld` 的 rPr 与段落级 pPr 的 defRPr；lstStyle 级默认不查（run 显式字号时永不生效，实测验证为误报源）。章节规范配套要求 fontSize 一律显式。
2. 新增 E_MANIFEST 错误码（manifest 不可读/JSON 坏），规格未列但语义合理，采纳。
