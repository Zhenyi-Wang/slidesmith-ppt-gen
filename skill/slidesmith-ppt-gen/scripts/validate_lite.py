#!/usr/bin/env python3
"""Lightweight OOXML structural validator for .pptx archives (stdlib only)."""

from __future__ import annotations

import argparse
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"

TOTAL_CHECKS = 9
SLIDE_PATH_RE = re.compile(r"^ppt/slides/slide(\d+)\.xml$")


@dataclass(frozen=True)
class ValidationIssue:
    """Represents a single structural validation failure."""

    code: str
    detail: str
    fix_hint: str

    def format_line(self) -> str:
        return f"FAIL {self.code}: {self.detail} → {self.fix_hint}"


def _resolve_opc_target(base_dir: str, target: str) -> str:
    if target.startswith("/"):
        return posixpath.normpath(target.lstrip("/"))
    return posixpath.normpath(posixpath.join(base_dir, target))


def _check_content_types(zf: zipfile.ZipFile, name_set: set[str]) -> list[ValidationIssue]:
    if "[Content_Types].xml" not in name_set:
        return [ValidationIssue("E_CT", "[Content_Types].xml is missing", "Add [Content_Types].xml at archive root declaring /ppt/presentation.xml")]
    try:
        ct_root = ET.fromstring(zf.read("[Content_Types].xml"))
    except ET.ParseError as exc:
        return [ValidationIssue("E_CT", f"[Content_Types].xml is not valid XML ({exc})", "Fix malformed XML syntax in [Content_Types].xml")]

    overrides = ct_root.findall(f"{{{NS_CT}}}Override") or ct_root.findall("Override")
    for elem in overrides:
        part_name = elem.attrib.get("PartName", "").lstrip("/")
        content_type = elem.attrib.get("ContentType", "")
        if part_name == "ppt/presentation.xml" and "presentationml.presentation" in content_type and "main" in content_type:
            return []

    return [ValidationIssue(
        "E_CT",
        "[Content_Types].xml does not declare the presentation main part",
        'Add <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
    )]


def _check_presentation(zf: zipfile.ZipFile, name_set: set[str]) -> tuple[ET.Element | None, list[ValidationIssue]]:
    if "ppt/presentation.xml" not in name_set:
        return None, [ValidationIssue("E_PRES", "ppt/presentation.xml is missing", "Ensure ppt/presentation.xml is present in the archive")]
    try:
        return ET.fromstring(zf.read("ppt/presentation.xml")), []
    except ET.ParseError as exc:
        return None, [ValidationIssue("E_PRES", f"ppt/presentation.xml is not valid XML ({exc})", "Fix malformed XML syntax in ppt/presentation.xml")]


def _check_slides_and_rels(
    zf: zipfile.ZipFile,
    name_set: set[str],
    slide_files: list[str],
    pres_root: ET.Element | None,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    parsed_slides: dict[str, ET.Element] = {}

    for sf in slide_files:
        try:
            parsed_slides[sf] = ET.fromstring(zf.read(sf))
        except ET.ParseError as exc:
            issues.append(
                ValidationIssue(
                    "E_SLIDE_XML",
                    f"{sf} is not valid XML ({exc})",
                    f"Fix malformed XML syntax in {sf}",
                )
            )

    if pres_root is not None:
        sld_id_lst = pres_root.find(f"{{{NS_P}}}sldIdLst")
        sld_ids = sld_id_lst.findall(f"{{{NS_P}}}sldId") if sld_id_lst is not None else []
        if len(slide_files) != len(sld_ids):
            issues.append(
                ValidationIssue(
                    "E_SLIDE_ORPHAN",
                    f"{len(slide_files)} slide files in ppt/slides/ vs {len(sld_ids)} <p:sldId> entries in ppt/presentation.xml",
                    "Ensure every ppt/slides/slideN.xml is registered once in <p:sldIdLst> of ppt/presentation.xml",
                )
            )

    checked_charts: set[str] = set()
    for sf in slide_files:
        rels_path = f"ppt/slides/_rels/{posixpath.basename(sf)}.rels"
        ref_rids: set[str] = set()
        if sf in parsed_slides:
            for elem in parsed_slides[sf].iter():
                for attr in (f"{{{NS_R}}}embed", f"{{{NS_R}}}id"):
                    val = elem.attrib.get(attr)
                    if val:
                        ref_rids.add(val)

        if rels_path not in name_set:
            if ref_rids:
                issues.append(
                    ValidationIssue(
                        "E_REL_MISSING",
                        f"{rels_path} is missing for {sf} (references {sorted(ref_rids)})",
                        f"Create {rels_path} defining Relationships for all referenced r:id/r:embed attributes",
                    )
                )
            continue

        try:
            rels_root = ET.fromstring(zf.read(rels_path))
        except ET.ParseError as exc:
            issues.append(
                ValidationIssue(
                    "E_REL_MISSING",
                    f"{rels_path} is not valid XML ({exc})",
                    f"Fix malformed XML syntax in {rels_path}",
                )
            )
            continue

        rel_map: dict[str, tuple[str, str, str]] = {}
        rel_elems = rels_root.findall(f"{{{NS_REL}}}Relationship") or rels_root.findall("Relationship")
        for rel in rel_elems:
            rid = rel.attrib.get("Id", "")
            if rid:
                rel_map[rid] = (
                    rel.attrib.get("Target", ""),
                    rel.attrib.get("TargetMode", ""),
                    rel.attrib.get("Type", ""),
                )

        for rid in sorted(ref_rids):
            if rid not in rel_map:
                issues.append(
                    ValidationIssue(
                        "E_REL_MISSING",
                        f"{sf} references {rid} which is absent in {rels_path}",
                        f'Add <Relationship Id="{rid}" .../> to {rels_path}',
                    )
                )

        for rid, (target, mode, rtype) in rel_map.items():
            if mode.lower() == "external":
                continue
            resolved = _resolve_opc_target("ppt/slides", target)
            is_chart = rtype.endswith("/chart") or resolved.startswith("ppt/charts/")
            if resolved not in name_set:
                issues.append(
                    ValidationIssue(
                        "E_REL_TARGET",
                        f"{rels_path} ({rid}) target '{target}' resolves to missing '{resolved}'",
                        f"Add '{resolved}' to the archive or fix Target in {rels_path}",
                    )
                )
                if is_chart and resolved not in checked_charts:
                    checked_charts.add(resolved)
                    issues.append(
                        ValidationIssue(
                            "E_CHART",
                            f"chart part '{resolved}' referenced by {rels_path} ({rid}) is missing",
                            f"Generate or restore '{resolved}' in the archive",
                        )
                    )
            elif is_chart and resolved not in checked_charts:
                checked_charts.add(resolved)
                try:
                    ET.fromstring(zf.read(resolved))
                except ET.ParseError as exc:
                    issues.append(
                        ValidationIssue(
                            "E_CHART",
                            f"chart part '{resolved}' is not valid XML ({exc})",
                            f"Fix malformed XML syntax in '{resolved}'",
                        )
                    )

    # E_EXT: only real shapes carry meaningful ext; the slide root group's
    # grpSpPr xfrm legitimately uses cx=0 cy=0 (PowerPoint writes it itself).
    SHAPE_TAGS = [f"{{{NS_P}}}{t}" for t in ("sp", "pic", "graphicFrame", "cxnSp")]
    for sf, slide_root in parsed_slides.items():
        shape_exts = (
            ext
            for tag in SHAPE_TAGS
            for sp in slide_root.iter(tag)
            for ext in sp.findall(f".//{{{NS_P}}}spPr/{{{NS_A}}}xfrm/{{{NS_A}}}ext")
        )
        for ext in shape_exts:
            cx_raw = ext.attrib.get("cx")
            cy_raw = ext.attrib.get("cy")
            if cx_raw is None or cy_raw is None:
                continue
            try:
                cx = int(cx_raw)
                cy = int(cy_raw)
            except ValueError:
                issues.append(
                    ValidationIssue(
                        "E_EXT",
                        f"{sf} has non-integer <a:ext> cx={cx_raw!r} cy={cy_raw!r}",
                        "Set positive integer EMU dimensions for cx and cy on <a:ext>",
                    )
                )
                continue
            if cx <= 0 or cy <= 0:
                issues.append(
                    ValidationIssue(
                        "E_EXT",
                        f"{sf} has non-positive <a:ext> cx={cx} cy={cy}",
                        "Ensure shape width (cx) and height (cy) on <a:ext> are > 0 EMU",
                    )
                )

    return issues


def validate_pptx(pptx_path: str | Path) -> list[ValidationIssue]:
    """Run all structural checks on a .pptx file and return a list of issues."""
    path = Path(pptx_path)
    try:
        with zipfile.ZipFile(path, "r") as zf:
            bad_member = zf.testzip()
            if bad_member is not None:
                return [
                    ValidationIssue(
                        "E_ZIP",
                        f"corrupted zip member '{bad_member}' (CRC mismatch)",
                        "Re-pack the .pptx archive cleanly without truncated or corrupted entries",
                    )
                ]
            names = zf.namelist()
            name_set = set(names)
            slide_files = sorted(
                (n for n in names if SLIDE_PATH_RE.match(n)),
                key=lambda n: int(SLIDE_PATH_RE.match(n).group(1)),
            )

            issues: list[ValidationIssue] = []
            issues.extend(_check_content_types(zf, name_set))
            pres_root, pres_issues = _check_presentation(zf, name_set)
            issues.extend(pres_issues)
            issues.extend(_check_slides_and_rels(zf, name_set, slide_files, pres_root))
            return issues
    except (zipfile.BadZipFile, OSError, EOFError, zlib.error, RuntimeError) as exc:
        return [
            ValidationIssue(
                "E_ZIP",
                f"cannot open '{path}' as valid zip ({exc})",
                "Verify the file exists and is a complete, uncorrupted .pptx zip archive",
            )
        ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate .pptx OOXML zip/XML structure.")
    parser.add_argument("pptx", help="Path to the .pptx file to validate")
    parser.add_argument("--quiet", action="store_true", help="Only print output when validation fails")
    args = parser.parse_args(argv)

    issues = validate_pptx(args.pptx)
    if issues:
        for issue in issues:
            print(issue.format_line())
        return 1
    if not args.quiet:
        print(f"PASS {TOTAL_CHECKS} checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
