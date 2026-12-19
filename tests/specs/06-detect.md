# 任务 6：实现 `skill/slidesmith-ppt-gen/scripts/detect.py`

先读 `docs/design-v2.md` §6（init 流程）、§7（EXTEND schema）、`CLAUDE.md`、`EXTEND.md.example`。风格参考 validate_lite.py。

## 目标
init 的环境探测器：一次跑完输出 JSON 报告，供 agent 引导用户做字体/渲染器选项卡并填写 EXTEND.md。纯标准库；跨平台分支收敛在本文件（主流程零平台分支的落地件）。

## 探测项（输出 JSON 结构）
```json
{
  "platform": "linux|darwin|win32",
  "node": {"version": "v22.24.0", "ok": true},
  "bun": {"version": null, "ok": false},
  "pptxgenjs": {"ok": false, "hint": "cd <skillDir>/scripts && npm install pptxgenjs"},
  "resvg": {"ok": false, "hint": "cd <skillDir>/scripts && npm install @resvg/resvg-js"},
  "render": {
    "engine_suggested": "soffice|office_com|osascript|none",
    "soffice": {"bin": "/usr/bin/soffice", "pdftoppm": true, "probe_ok": true, "probe_seconds": 0.9},
    "office_com": {"available": false, "reason": "not windows"},
    "osascript": {"available": false, "reason": "not darwin"}
  },
  "fonts": {
    "tool": "fc-list|powershell|system_profiler|none",
    "found": {"latin": {"Carlito": ["/usr/share/fonts/..."], "...": [...]},
              "ea": {"Noto Sans CJK SC": [...]}},
    "candidates": {"latin": ["Liberation Sans", "Carlito", "Arial", "Calibri"],
                   "ea": ["Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Sans CJK KR",
                          "Source Han Sans SC", "Microsoft YaHei"]},
    "ea_resolved": "Noto Sans CJK SC",
    "warnings": []
  },
  "skills_dir": {"path": "~/.claude/skills", "official_pptx": null}
}
```

## 各探测的实现要求
- `node/bun`：`--version` 子进程，3s 超时
- `pptxgenjs/resvg`：从 scripts/package.json 出发 `node -e "require.resolve(...)"`（ESM 下用 createRequire），失败置 ok=false 带 hint
- `soffice probe`：真渲染——用 zipfile 手写 1 页最小 pptx 到临时目录（参考 test_validate_lite 的 fixture 构造），soffice headless + `-env:UserInstallation` 隔离转 PDF，10s 超时；pdftoppm 存在性单独查
- `office_com / osascript`：非对应平台直接 unavailable+reason；对应平台才做真实探针（PowerShell COM 试开试关 / osascript tell），15s 超时
- `fonts`：linux 用 `fc-list : family file`（解析 family 名）；windows 用 PowerShell 查 `C:\Windows\Fonts` 注册表项；darwin 用 `system_profiler SPFontsDataType`（超时 20s，太慢就降级 none+warning）。candidates 是内建候选清单，逐个查在不在；`ea_resolved` 取第一个命中的 ea 候选；可变字体检测：fc-list 输出含 "variable" 标记则 warning（设计 §5 拒绝 VF）
- `skills_dir`：探测 `~/.claude/skills` 是否存在、里面有没有 `pptx`（官方 skill），有则记来源推断（目录有 .git → manual；有 plugin 痕迹 → marketplace，推断不出就 manual）

## 测试 `tests/test_detect.py`
- JSON 结构断言（必填键齐全）
- fc-list 解析逻辑：喂假输出字符串（mock subprocess），验证 family/file 解析与 ea_resolved 选择、VF warning
- 平台分支：非本平台探测直接 unavailable（linux 上 office_com 恒 false）
- soffice 真探针：本机有就真跑（skipUnless），断言 probe_ok=true
- 整体 `python3 detect.py` 实弹一次，贴 JSON 顶层键与 fonts/render 摘要

## 交付要求
- ≤400 行；禁止 git commit；跑通测试贴最终输出 + 实弹 JSON 摘要
