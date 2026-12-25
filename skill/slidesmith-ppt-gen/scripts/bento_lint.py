#!/usr/bin/env python3
"""Deterministic Bento geometry and font-size linter for .pptx decks (stdlib only).
确定性 Bento 几何与最小字号检查器（纯标准库，仅做硬断言，不猜排版）。

Contract / 契约:
- Always checks S_BOUNDS (against the deck's own slide size from ppt/presentation.xml
  <p:sldSz>, fallback 12192000x6858000 EMU, tol=0) and F_MINFONT (sz >= 1200).
- With --manifest lint.json, also checks P_COUNT, C_BOUNDS (manifest.canvas {w,h} px,
  fallback derived from slide size, else 1280x720 px), C_OVERLAP (>1px^2).
- Exit codes: 0=pass, 1=lint failure or unreadable input, 2=CLI usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"

CANVAS_W_EMU = 12192000  # fallback 1280px @ 96dpi in EMU
CANVAS_H_EMU = 6858000   # fallback 720px @ 96dpi in EMU
EMU_PER_PX = 9525        # 914400 / 96
MIN_FONT_SZ = 1200       # 12pt (hundredths of a point)
OVERLAP_AREA_MAX = 1.0   # px^2

SLIDE_PATH_RE = re.compile(r"^ppt/slides/slide(\d+)\.xml$")
SHAPE_TAGS = tuple(f"{{{NS_P}}}{t}" for t in ("sp", "pic", "graphicFrame", "cxnSp"))
# F_MINFONT scope: explicit runs only — rPr under a:r/a:fld and paragraph-level
# defRPr are checked; lstStyle lvl defaults (never rendered when runs set explicit
# sizes) are skipped to avoid false positives. Chapters always set fontSize.
FONT_TAGS = {f"{{{NS_A}}}rPr", f"{{{NS_A}}}defRPr"}
RUN_TAGS = {f"{{{NS_A}}}r", f"{{{NS_A}}}fld"}


@dataclass(frozen=True)
class LintIssue:
    """Single deterministic lint failure / 单条确定性 lint 问题."""

    code: str
    page: int | None
    detail: str
    fix_hint: str

    def format_line(self) -> str:
        prefix = f"page {self.page}: " if self.page is not None else ""
        return f"FAIL {self.code}: {prefix}{self.detail} → {self.fix_hint}"

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "page": self.page, "detail": self.detail}


def _parse_page_num(slide_path: str) -> int:
    match = SLIDE_PATH_RE.match(slide_path)
    return int(match.group(1)) if match else 0


def _find_xfrm(elem: ET.Element) -> ET.Element | None:
    xfrm = elem.find(f"{{{NS_P}}}spPr/{{{NS_A}}}xfrm")
    if xfrm is None and elem.tag == f"{{{NS_P}}}graphicFrame":
        xfrm = elem.find(f"{{{NS_P}}}xfrm")
    return xfrm


def _read_slide_size(zf: zipfile.ZipFile) -> tuple[int, int]:
    """Read actual slide size (EMU) from ppt/presentation.xml <p:sldSz>; fallback 16:9."""
    try:
        root = ET.fromstring(zf.read("ppt/presentation.xml"))
        sz = root.find(f"{{{NS_P}}}sldSz")
        if sz is not None:
            cx, cy = int(sz.attrib["cx"]), int(sz.attrib["cy"])
            if cx > 0 and cy > 0:
                return cx, cy
    except (KeyError, ValueError, ET.ParseError):
        pass
    return CANVAS_W_EMU, CANVAS_H_EMU


def _check_slide_bounds(slide_root: ET.Element, page: int, canvas_w: int, canvas_h: int) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for tag in SHAPE_TAGS:
        for shape in slide_root.iter(tag):
            xfrm = _find_xfrm(shape)
            if xfrm is None:
                continue
            off = xfrm.find(f"{{{NS_A}}}off")
            ext = xfrm.find(f"{{{NS_A}}}ext")
            if off is None or ext is None:
                continue
            try:
                x = int(off.attrib["x"])
                y = int(off.attrib["y"])
                cx = int(ext.attrib["cx"])
                cy = int(ext.attrib["cy"])
            except (KeyError, ValueError):
                issues.append(LintIssue(
                    "S_BOUNDS",
                    page,
                    f"<{shape.tag.split('}')[-1]}> has invalid/non-integer xfrm coordinates",
                    "Set integer EMU attributes x, y on <a:off> and cx, cy on <a:ext>",
                ))
                continue

            if x < 0 or y < 0 or x + cx > canvas_w or y + cy > canvas_h:
                issues.append(LintIssue(
                    "S_BOUNDS",
                    page,
                    f"<{shape.tag.split('}')[-1]}> rect ({x}, {y}, {x + cx}, {y + cy}) exceeds 0..{canvas_w}x0..{canvas_h} EMU",
                    "Adjust shape position/size via coords.mjs so off >= 0 and off+ext <= slide size EMU",
                ))
    return issues


def _check_slide_fonts(slide_root: ET.Element, page: int) -> list[LintIssue]:
    issues: list[LintIssue] = []
    parent_map = {c: p for p in slide_root.iter() for c in p}
    for elem in slide_root.iter():
        # a:endParaRPr 不在 FONT_TAGS 中，天然跳过
        if elem.tag not in FONT_TAGS:
            continue
        par = parent_map.get(elem)
        if par is None:
            continue
        if elem.tag == f"{{{NS_A}}}rPr" and par.tag not in RUN_TAGS:
            continue  # 非 run 级 rPr：占位/列表样式默认，不参与最小字号断言
        if elem.tag == f"{{{NS_A}}}defRPr" and par.tag != f"{{{NS_A}}}pPr":
            continue  # lstStyle 级默认：run 显式字号时永不生效
        sz_raw = elem.attrib.get("sz")
        if sz_raw is None:
            continue
        try:
            sz = int(sz_raw)
        except ValueError:
            issues.append(LintIssue(
                "F_MINFONT",
                page,
                f"<{elem.tag.split('}')[-1]}> has non-integer sz={sz_raw!r}",
                f"Set integer font size sz >= {MIN_FONT_SZ} (12pt)",
            ))
            continue
        if sz < MIN_FONT_SZ:
            issues.append(LintIssue(
                "F_MINFONT",
                page,
                f"<{elem.tag.split('}')[-1]}> font size sz={sz} (< {MIN_FONT_SZ}, 12pt)",
                f"Increase font size to at least 12pt (sz >= {MIN_FONT_SZ})",
            ))
    return issues


def _check_manifest(manifest: dict[str, Any], slide_count: int, design_w: int, design_h: int) -> list[LintIssue]:
    issues: list[LintIssue] = []
    declared_pages = manifest.get("pages")
    if declared_pages is not None and slide_count != int(declared_pages):
        issues.append(
            LintIssue(
                "P_COUNT",
                None,
                f"slide count {slide_count} != manifest pages {declared_pages}",
                "Regenerate deck or update manifest pages to match actual slide count",
            )
        )

    cards_by_page = manifest.get("cards", {})
    for page_key, cards in cards_by_page.items():
        page = int(page_key)
        rects: list[tuple[str, float, float, float, float]] = []
        for idx, card in enumerate(cards):
            cid = str(card.get("id", f"card-{idx}"))
            x, y = float(card["x"]), float(card["y"])
            w, h = float(card["w"]), float(card["h"])
            rects.append((cid, x, y, w, h))
            if w < 0 or h < 0 or x < 0 or y < 0 or x + w > design_w or y + h > design_h:
                issues.append(
                    LintIssue(
                        "C_BOUNDS",
                        page,
                        f"card '{cid}' ({x:g}, {y:g}, {w:g}, {h:g}) outside 0..{design_w}x0..{design_h} px",
                        f"Keep card x, y >= 0, w, h >= 0, and x+w <= {design_w}, y+h <= {design_h}",
                    )
                )

        # 两两检查同页卡片重叠面积
        for i in range(len(rects)):
            id1, x1, y1, w1, h1 = rects[i]
            for j in range(i + 1, len(rects)):
                id2, x2, y2, w2, h2 = rects[j]
                ix = min(x1 + w1, x2 + w2) - max(x1, x2)
                iy = min(y1 + h1, y2 + h2) - max(y1, y2)
                if ix > 0 and iy > 0 and ix * iy > OVERLAP_AREA_MAX:
                    issues.append(
                        LintIssue(
                            "C_OVERLAP",
                            page,
                            f"cards '{id1}' and '{id2}' overlap by {ix * iy:.1f}px^2 (> {OVERLAP_AREA_MAX:g}px^2)",
                            "Separate card rectangles in planning draft / Bento grid",
                        )
                    )
    return issues


def lint_pptx(pptx_path: str | Path, manifest: dict[str, Any] | None = None) -> list[LintIssue]:
    """Run deterministic Bento geometry & font checks on a .pptx file.
    对 .pptx 执行确定性几何与字号检查，返回问题列表。
    """
    path = Path(pptx_path)
    issues: list[LintIssue] = []
    try:
        with zipfile.ZipFile(path, "r") as zf:
            slide_files = sorted(
                (n for n in zf.namelist() if SLIDE_PATH_RE.match(n)),
                key=_parse_page_num,
            )
            canvas_w, canvas_h = _read_slide_size(zf)
            for sf in slide_files:
                page = _parse_page_num(sf)
                try:
                    slide_root = ET.fromstring(zf.read(sf))
                except ET.ParseError as exc:
                    issues.append(
                        LintIssue("E_SLIDE_XML", page, f"{sf} invalid XML ({exc})", f"Fix XML syntax in {sf}")
                    )
                    continue
                issues.extend(_check_slide_bounds(slide_root, page, canvas_w, canvas_h))
                issues.extend(_check_slide_fonts(slide_root, page))
    except (zipfile.BadZipFile, OSError, EOFError, zlib.error, RuntimeError) as exc:
        return [
            LintIssue("E_ZIP", None, f"cannot open '{path}' as valid zip ({exc})", "Verify .pptx archive is intact")
        ]

    if manifest is not None:
        cv = manifest.get("canvas")
        if isinstance(cv, dict) and cv.get("w") and cv.get("h"):
            dw, dh = int(cv["w"]), int(cv["h"])
        else:
            dw, dh = round(canvas_w / EMU_PER_PX), round(canvas_h / EMU_PER_PX)
        issues.extend(_check_manifest(manifest, len(slide_files), dw, dh))
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic Bento geometry and font-size linter for .pptx decks.")
    parser.add_argument("pptx", help="Path to the .pptx file to lint")
    parser.add_argument("--manifest", help="Optional path to lint.json planning-draft manifest")
    parser.add_argument("--json", action="store_true", dest="json_output", help="Emit JSON report for qa.json")
    parser.add_argument("--quiet", action="store_true", help="Only print human output when lint fails")
    args = parser.parse_args(argv)

    manifest_data: dict[str, Any] | None = None
    if args.manifest:
        try:
            manifest_data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            err = LintIssue("E_MANIFEST", None, f"cannot load manifest '{args.manifest}' ({exc})", "Fix manifest JSON")
            if args.json_output:
                print(json.dumps({"issues": [err.to_dict()], "passed": False}, ensure_ascii=False))
            else:
                print(err.format_line())
            return 1

    issues = lint_pptx(args.pptx, manifest_data)
    passed = len(issues) == 0
    if args.json_output:
        print(json.dumps({"issues": [i.to_dict() for i in issues], "passed": passed}, ensure_ascii=False))
        return 0 if passed else 1

    if issues:
        for issue in issues:
            print(issue.format_line())
        return 1

    if not args.quiet:
        check_count = 5 if manifest_data is not None else 2
        print(f"PASS {check_count} checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
