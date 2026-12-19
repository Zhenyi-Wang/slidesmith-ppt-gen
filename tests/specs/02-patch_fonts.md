# 任务 2：实现 `skill/slidesmith-ppt-gen/scripts/patch_fonts.py`

先读 `docs/design-v2.md` §5（字体系统）和 `CLAUDE.md`。上一任务的 validate_lite.py 和 tests/test_validate_lite.py 是现成的风格参考。

## 背景（为什么必须有这个脚本）
pptxgenjs 每个 run 只写 `<a:latin>` 字体槽，**没有 ea 槽**（已实证）。中日韩文字因此会静默回退宋体。本脚本在生成后做 OOXML 手术：给 slides / theme / charts 三处 XML 补齐 `<a:latin>` + `<a:ea>` 双槽位。

## ⚠️ 最重要的技术红线
禁止用 `xml.etree.ElementTree` 做**写回**——它会重写命名空间前缀，直接损坏 deck（上游已验证的坑）。用 `xml.dom.minidom`（保留原始前缀）解析并修改，`toxml()` 写回。只允许标准库。

## 三处手术
1. `ppt/theme/theme*.xml`：`<a:majorFont>` / `<a:minorFont>` 里的 `<a:latin typeface="...">` 改为指定 latin；`<a:ea typeface="...">` 插入或改为指定 ea
2. `ppt/slides/slideN.xml`：每个 `<a:rPr>` / `<a:defRPr>` / `<a:endParaRPr>`（含 `<a:lvl1pPr>` 等段落属性里的 defRPr）：已有 `<a:latin>` 改 typeface，缺失则插入；`<a:ea>` 同理缺失必插
3. `ppt/charts/chart*.xml`：`<c:txPr>` 下的 `a:p/a:pPr/a:defRPr` 同样处理（图表标题/图例/坐标轴的中文字体全靠它，漏了 WPS 必回退宋体）

## 子元素顺序（OOXML schema 硬约束）
`<a:latin>` `<a:ea>` `<a:cs>` 在 rPr 子元素里必须位于：fill/effect 系列之后、`<a:sym>` `<a:hlinkClick>` `<a:hlinkMouseOver>` `<a:rtl>` `<a:extLst>` 之前。插入点 = 这些后置锚元素中第一个之前；没有锚则追加为末尾子元素。插入顺序 latin → ea。

## CLI 契约
```
python3 patch_fonts.py deck.pptx --latin Carlito --ea "Source Han Sans SC" [--output out.pptx]
```
- 默认原地改写；`--output` 写新文件
- **幂等**：同一文件跑两遍结果一致（重复 typeface 不重复插入）
- 未发现任何 run 的文件不报错照常通过；zip 内其他成员字节级原样保留（图片等）
- 退出码：0 成功 / 1 输入文件坏（跑一遍 validate_lite 的逻辑自检可选，不做强依赖）/ 2 用法错误
- 结束打印统计：`patched: theme=1 slides=3 charts=2 runs=57`

## 测试 `tests/test_patch_fonts.py`
unittest；fixture 程序化构造（手写含多个 rPr、theme、chart XML 的最小 zip）：
- 三处 XML 各验证：latin 改写、ea 插入、锚元素顺序正确（latin/ea 在 sym/extLst 之前）
- 幂等性：patch 两次 == patch 一次
- 前缀保真：断言输出 XML 无 `ns0:` 污染
- 非 XML 成员（PNG 字节）原样保留
`python3 -m unittest tests.test_patch_fonts -v` 全绿。

## 交付要求
- 单文件 ≤350 行；错误提示面向 agent
- 跑通测试并贴最终输出；禁止 git commit
