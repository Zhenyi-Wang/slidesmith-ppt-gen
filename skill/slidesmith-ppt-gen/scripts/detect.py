#!/usr/bin/env python3
"""Environment detector for slidesmith-ppt-gen init (stdlib only).
slidesmith-ppt-gen 初始化环境探测器（仅用标准库）。

Cross-platform probes (Linux / macOS / Windows) are isolated here so the main
deck-building pipeline remains platform-agnostic.
跨平台探测分支收敛于本模块，保证主流程零平台分支。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
LATIN_CANDIDATES = ["Liberation Sans", "Carlito", "Arial", "Calibri"]
EA_CANDIDATES = ["Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Sans CJK KR", "Source Han Sans SC", "Microsoft YaHei"]
VF_WORD_RE = re.compile(r"\bvariable\b", re.IGNORECASE)

# Minimal 1-slide OOXML skeleton for real soffice PDF conversion probe
# 用于 soffice 真渲染探针的最小单页 OOXML 骨架
_NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"
_NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_SP_TREE = '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>'
_PROBE_PARTS: dict[str, str] = {
    "[Content_Types].xml": (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="{_NS_CT}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '<Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/></Types>'
    ),
    "_rels/.rels": (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{_NS_REL}">'
        f'<Relationship Id="rId1" Type="{_NS_R}/officeDocument" Target="ppt/presentation.xml"/></Relationships>'
    ),
    "ppt/presentation.xml": (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation xmlns:p="{_NS_P}" xmlns:r="{_NS_R}">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId2"/></p:sldMasterIdLst>'
        '<p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst>'
        '<p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>'
    ),
    "ppt/_rels/presentation.xml.rels": (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{_NS_REL}">'
        f'<Relationship Id="rId1" Type="{_NS_R}/slide" Target="slides/slide1.xml"/>'
        f'<Relationship Id="rId2" Type="{_NS_R}/slideMaster" Target="slideMasters/slideMaster1.xml"/></Relationships>'
    ),
    "ppt/slides/slide1.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld xmlns:p="{_NS_P}" xmlns:a="{_NS_A}" xmlns:r="{_NS_R}">{_SP_TREE}</p:sld>',
    "ppt/slides/_rels/slide1.xml.rels": (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{_NS_REL}">'
        f'<Relationship Id="rId1" Type="{_NS_R}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/></Relationships>'
    ),
    "ppt/slideLayouts/slideLayout1.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldLayout xmlns:p="{_NS_P}" xmlns:a="{_NS_A}">{_SP_TREE}</p:sldLayout>',
    "ppt/slideMasters/slideMaster1.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldMaster xmlns:p="{_NS_P}" xmlns:a="{_NS_A}">{_SP_TREE}</p:sldMaster>',
}


def normalize_platform(raw_platform: str | None = None) -> str:
    """Normalize sys.platform to 'linux', 'darwin', or 'win32'."""
    plat = raw_platform if raw_platform is not None else sys.platform
    if plat.startswith("linux"):
        return "linux"
    if plat == "darwin":
        return "darwin"
    if plat.startswith("win"):
        return "win32"
    return plat


def probe_cli_version(binary: str, timeout: int = 3) -> dict[str, Any]:
    """Probe a CLI runtime (node/bun) via --version with a 3s timeout."""
    exe = shutil.which(binary)
    if not exe:
        return {"version": None, "ok": False}
    try:
        res = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=timeout, check=False)
        ver = res.stdout.strip().splitlines()[0].strip() if res.stdout.strip() else ""
        if res.returncode == 0 and ver:
            return {"version": ver, "ok": True}
    except (subprocess.TimeoutExpired, OSError):
        pass
    return {"version": None, "ok": False}


def probe_node_package(pkg_name: str, scripts_dir: Path = SCRIPTS_DIR, timeout: int = 5) -> dict[str, Any]:
    """Check whether an npm package is resolvable from scripts/package.json."""
    hint = f"cd {scripts_dir} && npm install {pkg_name}"
    node_bin = shutil.which("node")
    pkg_json = scripts_dir / "package.json"
    if not node_bin or not pkg_json.is_file():
        return {"ok": False, "hint": hint}
    js = "import { createRequire } from 'node:module'; createRequire(process.argv[1]).resolve(process.argv[2]);"
    try:
        res = subprocess.run([node_bin, "-e", js, str(pkg_json), pkg_name], capture_output=True, text=True, timeout=timeout, check=False)
        if res.returncode == 0:
            return {"ok": True}
    except (subprocess.TimeoutExpired, OSError):
        pass
    return {"ok": False, "hint": hint}


def _write_minimal_probe_pptx(dest: Path) -> None:
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in _PROBE_PARTS.items():
            zf.writestr(arcname, content.encode("utf-8"))


def probe_soffice(timeout: int = 10) -> dict[str, Any]:
    """Probe soffice with real headless PDF conversion + standalone pdftoppm check."""
    soffice_bin = shutil.which("soffice")
    has_pdftoppm = bool(shutil.which("pdftoppm"))
    if not soffice_bin:
        return {"bin": None, "pdftoppm": has_pdftoppm, "probe_ok": False, "probe_seconds": None}
    try:
        with tempfile.TemporaryDirectory(prefix="sspg-detect-") as tmp:
            tmp_path = Path(tmp)
            pptx_path, pdf_dir, profile_dir = tmp_path / "probe.pptx", tmp_path / "out", tmp_path / "profile"
            pdf_dir.mkdir(parents=True, exist_ok=True)
            _write_minimal_probe_pptx(pptx_path)
            cmd = [soffice_bin, "--headless", f"-env:UserInstallation={profile_dir.as_uri()}", "--convert-to", "pdf", "--outdir", str(pdf_dir), str(pptx_path)]
            t0 = time.monotonic()
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
            elapsed = round(time.monotonic() - t0, 3)
            pdf_out = pdf_dir / "probe.pdf"
            probe_ok = res.returncode == 0 and pdf_out.is_file() and pdf_out.stat().st_size > 0
            return {"bin": soffice_bin, "pdftoppm": has_pdftoppm, "probe_ok": probe_ok, "probe_seconds": elapsed}
    except (subprocess.TimeoutExpired, OSError):
        return {"bin": soffice_bin, "pdftoppm": has_pdftoppm, "probe_ok": False, "probe_seconds": None}


def _run_app_probe(cmd: list[str], timeout: int) -> dict[str, Any]:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        if res.returncode == 0:
            return {"available": True, "reason": None}
        return {"available": False, "reason": res.stderr.strip() or res.stdout.strip() or f"exit {res.returncode}"}
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": f"timeout after {timeout}s"}
    except OSError as exc:
        return {"available": False, "reason": str(exc)}


def probe_office_com(platform: str, timeout: int = 15) -> dict[str, Any]:
    """Probe PowerPoint COM automation on Windows; unavailable elsewhere."""
    if platform != "win32":
        return {"available": False, "reason": "not windows"}
    ps_bin = shutil.which("powershell")
    if not ps_bin:
        return {"available": False, "reason": "powershell not found"}
    return _run_app_probe([ps_bin, "-NoProfile", "-Command", "$app = New-Object -ComObject PowerPoint.Application; $app.Quit()"], timeout)


def probe_osascript(platform: str, timeout: int = 15) -> dict[str, Any]:
    """Probe PowerPoint AppleScript automation on macOS; unavailable elsewhere."""
    if platform != "darwin":
        return {"available": False, "reason": "not darwin"}
    osa_bin = shutil.which("osascript")
    if not osa_bin:
        return {"available": False, "reason": "osascript not found"}
    return _run_app_probe([osa_bin, "-e", 'tell application "Microsoft PowerPoint" to get name'], timeout)


def probe_render(platform: str) -> dict[str, Any]:
    """Probe all render channels and suggest the best available engine."""
    soffice = probe_soffice()
    office_com = probe_office_com(platform)
    osascript = probe_osascript(platform)
    if office_com["available"]:
        suggested = "office_com"
    elif osascript["available"]:
        suggested = "osascript"
    elif soffice["probe_ok"] and soffice["pdftoppm"]:
        suggested = "soffice"
    else:
        suggested = "none"
    return {"engine_suggested": suggested, "soffice": soffice, "office_com": office_com, "osascript": osascript}


def _build_font_result(
    tool: str,
    latin_found: dict[str, list[str]],
    ea_found: dict[str, list[str]],
    warnings: list[str],
    latin_candidates: list[str] | None = None,
    ea_candidates: list[str] | None = None,
) -> dict[str, Any]:
    l_cands = list(latin_candidates or LATIN_CANDIDATES)
    e_cands = list(ea_candidates or EA_CANDIDATES)
    ea_resolved = next((cand for cand in e_cands if ea_found.get(cand)), None)
    return {
        "tool": tool,
        "found": {"latin": latin_found, "ea": ea_found},
        "candidates": {"latin": l_cands, "ea": e_cands},
        "ea_resolved": ea_resolved,
        "warnings": warnings,
    }


def parse_fc_list_output(
    output: str,
    latin_candidates: list[str] | None = None,
    ea_candidates: list[str] | None = None,
) -> dict[str, Any]:
    """Parse `fc-list : family file [variable]` output, rejecting variable fonts.
    解析 fc-list 输出，按候选清单归类并拒绝可变字体（VF）。
    """
    l_cands, e_cands = list(latin_candidates or LATIN_CANDIDATES), list(ea_candidates or EA_CANDIDATES)
    latin_map, ea_map = {c.lower(): c for c in l_cands}, {c.lower(): c for c in e_cands}
    latin_found: dict[str, list[str]] = {}
    ea_found: dict[str, list[str]] = {}
    warnings: list[str] = []
    seen_warnings: set[str] = set()

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or ": " not in line:
            continue
        file_part, rest = line.split(": ", 1)
        file_path = file_part.strip()
        # 区分 `:variable=True/False` 与裸 `variable` 标记
        if ":variable=" in rest:
            families_part, var_flag = rest.rsplit(":variable=", 1)
            is_vf = var_flag.strip().lower().startswith("true")
        else:
            is_vf = bool(VF_WORD_RE.search(rest))
            families_part = re.sub(r"\s*[:(]?\bvariable\b\)?", "", rest, flags=re.IGNORECASE)

        for fam in (f.strip() for f in families_part.split(",") if f.strip()):
            key = fam.lower()
            target_dict, canonical = (latin_found, latin_map[key]) if key in latin_map else (ea_found, ea_map[key]) if key in ea_map else (None, None)
            if target_dict is None or canonical is None:
                continue
            if is_vf:
                warn = f"Variable font rejected (static font required): {canonical} ({file_path})"
                if warn not in seen_warnings:
                    seen_warnings.add(warn)
                    warnings.append(warn)
                continue
            paths = target_dict.setdefault(canonical, [])
            if file_path not in paths:
                paths.append(file_path)

    return _build_font_result("fc-list", latin_found, ea_found, warnings, l_cands, e_cands)


def _probe_fonts_linux(timeout: int = 10) -> dict[str, Any]:
    fc_bin = shutil.which("fc-list")
    if not fc_bin:
        return _build_font_result("none", {}, {}, ["fc-list not found in PATH"])
    try:
        res = subprocess.run([fc_bin, ":", "family", "file", "variable"], capture_output=True, text=True, timeout=timeout, check=False)
        if res.returncode != 0:
            return _build_font_result("none", {}, {}, [f"fc-list exited with {res.returncode}"])
        return parse_fc_list_output(res.stdout)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return _build_font_result("none", {}, {}, [f"fc-list failed: {exc}"])


def _probe_fonts_windows(timeout: int = 15) -> dict[str, Any]:
    ps_bin = shutil.which("powershell")
    if not ps_bin:
        return _build_font_result("none", {}, {}, ["powershell not found in PATH"])
    ps_script = (
        "$paths = @('HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Fonts',"
        "'HKCU:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Fonts');"
        "foreach ($p in $paths) { if (Test-Path $p) { $item = Get-ItemProperty $p; "
        "foreach ($prop in $item.PSObject.Properties) { if ($prop.Name -notlike 'PS*') { Write-Output ($prop.Name + '|' + $prop.Value) } } } }"
    )
    try:
        res = subprocess.run([ps_bin, "-NoProfile", "-Command", ps_script], capture_output=True, text=True, timeout=timeout, check=False)
        if res.returncode != 0:
            return _build_font_result("none", {}, {}, [f"powershell font query failed: {res.returncode}"])
    except (subprocess.TimeoutExpired, OSError) as exc:
        return _build_font_result("none", {}, {}, [f"powershell font query failed: {exc}"])
    latin_found, ea_found = {}, {}
    for line in res.stdout.splitlines():
        if "|" not in line:
            continue
        reg_name, reg_val = line.split("|", 1)
        font_path = reg_val.strip()
        if font_path and ":" not in font_path and not font_path.startswith("\\"):
            font_path = f"C:\\Windows\\Fonts\\{font_path}"
        reg_lower = reg_name.lower()
        for cand in LATIN_CANDIDATES:
            if cand.lower() in reg_lower:
                latin_found.setdefault(cand, []).append(font_path)
        for cand in EA_CANDIDATES:
            if cand.lower() in reg_lower:
                ea_found.setdefault(cand, []).append(font_path)
    return _build_font_result("powershell", latin_found, ea_found, [])


def _probe_fonts_darwin(timeout: int = 20) -> dict[str, Any]:
    sp_bin = shutil.which("system_profiler")
    if not sp_bin:
        return _build_font_result("none", {}, {}, ["system_profiler not found in PATH"])
    try:
        res = subprocess.run([sp_bin, "SPFontsDataType", "-json"], capture_output=True, text=True, timeout=timeout, check=False)
        if res.returncode != 0:
            return _build_font_result("none", {}, {}, [f"system_profiler exited with {res.returncode}"])
        data = json.loads(res.stdout)
    except subprocess.TimeoutExpired:
        return _build_font_result("none", {}, {}, [f"system_profiler timed out after {timeout}s; degraded to none"])
    except (OSError, json.JSONDecodeError) as exc:
        return _build_font_result("none", {}, {}, [f"system_profiler failed: {exc}"])

    latin_map, ea_map = {c.lower(): c for c in LATIN_CANDIDATES}, {c.lower(): c for c in EA_CANDIDATES}
    latin_found, ea_found = {}, {}
    for entry in data.get("SPFontsDataType", []):
        fpath = str(entry.get("path", ""))
        for tf in entry.get("typefaces", []):
            key = str(tf.get("family", "") or tf.get("_name", "")).strip().lower()
            if key in latin_map and fpath:
                latin_found.setdefault(latin_map[key], []).append(fpath)
            elif key in ea_map and fpath:
                ea_found.setdefault(ea_map[key], []).append(fpath)
    return _build_font_result("system_profiler", latin_found, ea_found, [])


def probe_fonts(platform: str) -> dict[str, Any]:
    """Probe installed fonts according to the current OS."""
    if platform == "linux":
        return _probe_fonts_linux()
    if platform == "win32":
        return _probe_fonts_windows()
    if platform == "darwin":
        return _probe_fonts_darwin()
    return _build_font_result("none", {}, {}, [f"unsupported platform for font probe: {platform}"])


def probe_skills_dir(home_dir: Path | None = None) -> dict[str, Any]:
    """Probe ~/.claude/skills and infer official pptx skill source if present."""
    base = home_dir if home_dir is not None else Path.home()
    pptx_dir = base / ".claude" / "skills" / "pptx"
    official_pptx: dict[str, Any] | None = None

    if pptx_dir.exists():
        revision: str | None = None
        if (pptx_dir / ".git").exists():
            source = "manual"
            try:
                res = subprocess.run(["git", "-C", str(pptx_dir), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=3, check=False)
                if res.returncode == 0 and res.stdout.strip():
                    revision = res.stdout.strip()
            except (subprocess.TimeoutExpired, OSError):
                pass
        else:
            resolved_str = str(pptx_dir.resolve()).lower()
            has_plugin = any((pptx_dir / f).exists() for f in (".claude-plugin", "plugin.json", "marketplace.json")) or "marketplace" in resolved_str or "plugins" in resolved_str
            source = "marketplace" if has_plugin else "manual"
        official_pptx = {"source": source, "revision": revision}

    return {"path": "~/.claude/skills", "official_pptx": official_pptx}


def detect_all() -> dict[str, Any]:
    """Run all environment probes and return the structured JSON report."""
    platform = normalize_platform()
    return {
        "platform": platform,
        "node": probe_cli_version("node"),
        "bun": probe_cli_version("bun"),
        "pptxgenjs": probe_node_package("pptxgenjs"),
        "resvg": probe_node_package("@resvg/resvg-js"),
        "render": probe_render(platform),
        "fonts": probe_fonts(platform),
        "skills_dir": probe_skills_dir(),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint: print environment detection JSON to stdout."""
    parser = argparse.ArgumentParser(description="Probe runtime, renderers, and fonts for slidesmith-ppt-gen.")
    parser.add_argument("--compact", action="store_true", help="Output compact single-line JSON")
    args = parser.parse_args(argv)
    print(json.dumps(detect_all(), indent=None if args.compact else 2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
