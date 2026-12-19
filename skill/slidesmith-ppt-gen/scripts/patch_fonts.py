#!/usr/bin/env python3
"""Post-process .pptx OOXML fonts across theme, slides, and charts (stdlib only).

Uses xml.dom.minidom (never ElementTree) for XML write-back so original
namespace prefixes are preserved without ns0: pollution.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
import xml.dom.minidom as minidom
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.parsers.expat import ExpatError

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_C = "http://schemas.openxmlformats.org/drawingml/2006/chart"

THEME_PATH_RE = re.compile(r"^ppt/theme/theme\d*\.xml$")
SLIDE_PATH_RE = re.compile(r"^ppt/slides/slide\d+\.xml$")
CHART_PATH_RE = re.compile(r"^ppt/charts/chart\d*\.xml$")

RPR_TAGS = ("rPr", "defRPr", "endParaRPr")
RPR_LATIN_ANCHORS = ("ea", "cs", "sym", "hlinkClick", "hlinkMouseOver", "rtl", "extLst")
RPR_EA_ANCHORS = ("cs", "sym", "hlinkClick", "hlinkMouseOver", "rtl", "extLst")
THEME_LATIN_ANCHORS = ("ea", "cs", "font", "extLst")
THEME_EA_ANCHORS = ("cs", "font", "extLst")


@dataclass(frozen=True)
class PatchStats:
    """Summary counts of patched OOXML parts and run-property elements."""

    theme: int = 0
    slides: int = 0
    charts: int = 0
    runs: int = 0

    def format_line(self) -> str:
        return (
            f"patched: theme={self.theme} slides={self.slides} "
            f"charts={self.charts} runs={self.runs}"
        )


class PatchFontsError(Exception):
    """Raised when the input .pptx archive or target XML is invalid."""


def _make_drawingml_element(
    doc: minidom.Document,
    parent: minidom.Element,
    local_name: str,
) -> minidom.Element:
    """Create a DrawingML element matching the parent's namespace prefix."""
    if parent.prefix:
        return doc.createElementNS(NS_A, f"{parent.prefix}:{local_name}")
    if parent.namespaceURI == NS_A:
        return doc.createElementNS(NS_A, local_name)
    return doc.createElementNS(NS_A, f"a:{local_name}")


def _upsert_font_slot(
    doc: minidom.Document,
    parent: minidom.Element,
    local_name: str,
    typeface: str,
    trailing_anchors: tuple[str, ...],
) -> None:
    """Update existing <a:latin>/<a:ea> typeface or insert before trailing anchors."""
    direct_a_children = [
        node
        for node in parent.childNodes
        if node.nodeType == node.ELEMENT_NODE and node.namespaceURI == NS_A
    ]
    for child in direct_a_children:
        if child.localName == local_name:
            child.setAttribute("typeface", typeface)
            return

    anchor = next(
        (child for child in direct_a_children if child.localName in trailing_anchors),
        None,
    )
    new_elem = _make_drawingml_element(doc, parent, local_name)
    new_elem.setAttribute("typeface", typeface)
    if anchor is not None:
        parent.insertBefore(new_elem, anchor)
    else:
        parent.appendChild(new_elem)


def _patch_rpr(
    doc: minidom.Document,
    rpr: minidom.Element,
    latin: str,
    ea: str,
) -> None:
    """Ensure <a:latin> and <a:ea> slots on an rPr/defRPr/endParaRPr element."""
    _upsert_font_slot(doc, rpr, "latin", latin, RPR_LATIN_ANCHORS)
    _upsert_font_slot(doc, rpr, "ea", ea, RPR_EA_ANCHORS)


def _parse_xml(part_name: str, xml_bytes: bytes) -> minidom.Document:
    try:
        return minidom.parseString(xml_bytes)
    except ExpatError as exc:
        raise PatchFontsError(
            f"Malformed XML in {part_name} ({exc}) -> fix XML syntax before patching"
        ) from exc


def _patch_theme_xml(part_name: str, xml_bytes: bytes, latin: str, ea: str) -> bytes:
    doc = _parse_xml(part_name, xml_bytes)
    for container_name in ("majorFont", "minorFont"):
        for container in doc.getElementsByTagNameNS(NS_A, container_name):
            _upsert_font_slot(doc, container, "latin", latin, THEME_LATIN_ANCHORS)
            _upsert_font_slot(doc, container, "ea", ea, THEME_EA_ANCHORS)
    return doc.toxml(encoding="utf-8")


def _patch_slide_xml(
    part_name: str,
    xml_bytes: bytes,
    latin: str,
    ea: str,
) -> tuple[bytes, int]:
    doc = _parse_xml(part_name, xml_bytes)
    runs = 0
    for tag in RPR_TAGS:
        for rpr in doc.getElementsByTagNameNS(NS_A, tag):
            _patch_rpr(doc, rpr, latin, ea)
            runs += 1
    return doc.toxml(encoding="utf-8"), runs


def _patch_chart_xml(
    part_name: str,
    xml_bytes: bytes,
    latin: str,
    ea: str,
) -> tuple[bytes, int]:
    doc = _parse_xml(part_name, xml_bytes)
    runs = 0
    for txpr in doc.getElementsByTagNameNS(NS_C, "txPr"):
        for tag in RPR_TAGS:
            for rpr in txpr.getElementsByTagNameNS(NS_A, tag):
                _patch_rpr(doc, rpr, latin, ea)
                runs += 1
    return doc.toxml(encoding="utf-8"), runs


def patch_pptx(
    input_path: Path,
    latin: str,
    ea: str,
    output_path: Path | None = None,
) -> PatchStats:
    """Patch latin and ea font slots in a .pptx archive and return stats."""
    if not input_path.is_file():
        raise PatchFontsError(
            f"Input file not found: {input_path} -> pass an existing .pptx file path"
        )

    dest_path = output_path if output_path is not None else input_path
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    theme_count = 0
    slide_count = 0
    chart_count = 0
    run_count = 0

    tmp_fd, tmp_name = tempfile.mkstemp(
        prefix=".patch_fonts_",
        suffix=".pptx.tmp",
        dir=str(dest_path.parent),
    )
    os.close(tmp_fd)
    tmp_path = Path(tmp_name)

    try:
        try:
            with zipfile.ZipFile(input_path, "r") as zin, zipfile.ZipFile(
                tmp_path, "w"
            ) as zout:
                for info in zin.infolist():
                    data = zin.read(info.filename)
                    if THEME_PATH_RE.match(info.filename):
                        data = _patch_theme_xml(info.filename, data, latin, ea)
                        theme_count += 1
                    elif SLIDE_PATH_RE.match(info.filename):
                        data, runs = _patch_slide_xml(info.filename, data, latin, ea)
                        slide_count += 1
                        run_count += runs
                    elif CHART_PATH_RE.match(info.filename):
                        data, runs = _patch_chart_xml(info.filename, data, latin, ea)
                        chart_count += 1
                        run_count += runs
                    zout.writestr(info, data)
        except zipfile.BadZipFile as exc:
            raise PatchFontsError(
                f"Invalid .pptx archive '{input_path}' ({exc}) -> regenerate or repair the zip file"
            ) from exc

        os.replace(tmp_path, dest_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise

    return PatchStats(
        theme=theme_count,
        slides=slide_count,
        charts=chart_count,
        runs=run_count,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Patch <a:latin> and <a:ea> font slots in .pptx theme, slides, and charts.",
    )
    parser.add_argument("pptx", help="Path to input .pptx file")
    parser.add_argument("--latin", required=True, help="Latin font family name")
    parser.add_argument("--ea", required=True, help="East Asian font family name")
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output .pptx path (defaults to in-place rewrite)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.latin.strip() or not args.ea.strip():
        parser.error("--latin and --ea must be non-empty font names")

    output_path = Path(args.output) if args.output is not None else None
    try:
        stats = patch_pptx(Path(args.pptx), args.latin, args.ea, output_path)
    except PatchFontsError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(stats.format_line())
    return 0


if __name__ == "__main__":
    sys.exit(main())
