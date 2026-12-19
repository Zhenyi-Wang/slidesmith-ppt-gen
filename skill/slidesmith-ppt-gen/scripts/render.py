#!/usr/bin/env python3
"""QA render adapter: convert .pptx decks into per-slide PNG images."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path

SLIDE_PATH_RE = re.compile(r"^ppt/slides/slide\d+\.xml$")
PAGE_PNG_RE = re.compile(r"^page-(\d+)\.png$")

EXIT_OK = 0
EXIT_RENDER_FAIL = 1
EXIT_USAGE = 2
EXIT_UNAVAILABLE = 3

SOFFICE_TIMEOUT_SEC = 60
PROBE_TIMEOUT_SEC = 10


def log(msg: str) -> None:
    """Write a timestamped diagnostic message to stderr."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", file=sys.stderr, flush=True)


def count_pptx_slides(pptx_path: Path) -> int:
    """Count slide XML entries inside a .pptx archive."""
    with zipfile.ZipFile(pptx_path, "r") as zf:
        return sum(1 for name in zf.namelist() if SLIDE_PATH_RE.match(name))


def probe_office_com(timeout: int = PROBE_TIMEOUT_SEC) -> bool:
    """Probe PowerPoint COM availability on Windows (returns False elsewhere)."""
    if sys.platform != "win32" or not shutil.which("powershell"):
        return False
    cmd = [
        "powershell",
        "-NoProfile",
        "-Command",
        "$app = New-Object -ComObject PowerPoint.Application; $app.Quit()",
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        return res.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def probe_osascript(timeout: int = PROBE_TIMEOUT_SEC) -> bool:
    """Probe Microsoft PowerPoint AppleScript availability on macOS."""
    if sys.platform != "darwin" or not shutil.which("osascript"):
        return False
    cmd = ["osascript", "-e", 'tell application "Microsoft PowerPoint" to get name']
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        return res.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def probe_soffice() -> bool:
    """Check whether both soffice and pdftoppm are available in PATH."""
    return bool(shutil.which("soffice") and shutil.which("pdftoppm"))


def render_office_com(pptx_path: Path, outdir: Path) -> list[str]:
    """Placeholder for M3 Windows PowerPoint COM renderer."""
    raise RuntimeError("engine scheduled for M3")


def render_osascript(pptx_path: Path, outdir: Path) -> list[str]:
    """Placeholder for M3 macOS PowerPoint AppleScript renderer."""
    raise RuntimeError("engine scheduled for M3")


def _normalize_page_pngs(outdir: Path) -> list[str]:
    """Normalize pdftoppm output names (e.g. page-1.png -> page-01.png) and sort."""
    found: list[tuple[int, Path]] = []
    for item in outdir.iterdir():
        if not item.is_file():
            continue
        match = PAGE_PNG_RE.match(item.name)
        if match:
            found.append((int(match.group(1)), item))

    found.sort(key=lambda pair: pair[0])
    width = max(2, len(str(found[-1][0]))) if found else 2
    result: list[str] = []
    for num, path in found:
        target_name = f"page-{num:0{width}d}.png"
        target_path = outdir / target_name
        if path.name != target_name and not target_path.exists():
            path.rename(target_path)
        else:
            target_name = path.name
        result.append(target_name)
    return result


def render_soffice(
    pptx_path: Path,
    outdir: Path,
    timeout: int = SOFFICE_TIMEOUT_SEC,
) -> list[str]:
    """Render pptx to PNGs via headless LibreOffice PDF export + pdftoppm."""
    if not probe_soffice():
        raise FileNotFoundError("soffice or pdftoppm not found in PATH")

    slide_count = count_pptx_slides(pptx_path)
    if slide_count <= 0:
        raise RuntimeError(f"No slides found in {pptx_path}")

    outdir.mkdir(parents=True, exist_ok=True)
    profile_dir = Path(tempfile.gettempdir()) / f"sspg-lo-{os.getpid()}"
    profile_uri = profile_dir.as_uri()

    try:
        with tempfile.TemporaryDirectory(prefix="sspg-pdf-") as pdf_tmp:
            pdf_tmpdir = Path(pdf_tmp)
            soffice_cmd = [
                "soffice",
                "--headless",
                f"-env:UserInstallation={profile_uri}",
                "--convert-to",
                "pdf",
                "--outdir",
                str(pdf_tmpdir),
                str(pptx_path),
            ]

            last_err = ""
            for attempt in range(1, 3):
                log(f"Running soffice (attempt {attempt}/2)...")
                try:
                    res = subprocess.run(
                        soffice_cmd,
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                        check=False,
                    )
                    if res.returncode == 0:
                        break
                    last_err = res.stderr.strip() or res.stdout.strip() or f"exit {res.returncode}"
                    raise RuntimeError(f"soffice failed: {last_err}")
                except subprocess.TimeoutExpired:
                    last_err = f"soffice timed out after {timeout}s"
                    log(f"{last_err} on attempt {attempt}/2")
                    if attempt == 2:
                        raise RuntimeError(last_err)

            expected_pdf = pdf_tmpdir / f"{pptx_path.stem}.pdf"
            if not expected_pdf.is_file():
                pdfs = list(pdf_tmpdir.glob("*.pdf"))
                if not pdfs:
                    raise RuntimeError("soffice completed but produced no PDF")
                expected_pdf = pdfs[0]

            ppm_prefix = outdir / "page"
            ppm_cmd = ["pdftoppm", "-png", "-r", "96", str(expected_pdf), str(ppm_prefix)]
            log("Running pdftoppm...")
            ppm_res = subprocess.run(ppm_cmd, capture_output=True, text=True, check=False)
            if ppm_res.returncode != 0:
                err = ppm_res.stderr.strip() or ppm_res.stdout.strip() or f"exit {ppm_res.returncode}"
                raise RuntimeError(f"pdftoppm failed: {err}")

            files = _normalize_page_pngs(outdir)
            if len(files) != slide_count:
                raise RuntimeError(
                    f"Page count mismatch: pptx has {slide_count} slides, rendered {len(files)} PNGs"
                )
            return files
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


def resolve_auto_engine() -> str:
    """Select the best available engine for the current platform."""
    platform = sys.platform
    if platform == "win32":
        if probe_office_com():
            return "office_com"
        return "soffice" if probe_soffice() else "none"
    if platform == "darwin":
        if probe_osascript():
            return "osascript"
        return "soffice" if probe_soffice() else "none"
    return "soffice" if probe_soffice() else "none"


def _emit_json(payload: dict[str, object]) -> None:
    print(json.dumps(payload, ensure_ascii=False), flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render .pptx slides to PNG images for visual QA.")
    parser.add_argument("pptx", help="Path to input .pptx file")
    parser.add_argument("--outdir", default=".", help="Directory to write page-XX.png files")
    parser.add_argument(
        "--engine",
        choices=("auto", "office_com", "osascript", "soffice", "none"),
        default="auto",
        help="Rendering engine (default: auto)",
    )
    args = parser.parse_args(argv)

    engine = args.engine
    if engine == "auto":
        engine = resolve_auto_engine()
        log(f"Auto-selected engine: {engine}")

    if engine == "none":
        log("Visual QA skipped (renderer=none)")
        _emit_json({"engine": "none", "warning": "visual QA skipped (renderer=none)"})
        return EXIT_OK

    pptx_path = Path(args.pptx)
    if not pptx_path.is_file():
        log(f"Input file not found: {pptx_path}")
        return EXIT_RENDER_FAIL

    outdir = Path(args.outdir)
    start = time.monotonic()

    try:
        if engine == "office_com":
            if not probe_office_com():
                log("office_com engine is unavailable on this host")
                return EXIT_UNAVAILABLE
            files = render_office_com(pptx_path, outdir)
        elif engine == "osascript":
            if not probe_osascript():
                log("osascript engine is unavailable on this host")
                return EXIT_UNAVAILABLE
            files = render_osascript(pptx_path, outdir)
        elif engine == "soffice":
            if not probe_soffice():
                log("soffice or pdftoppm is unavailable in PATH")
                return EXIT_UNAVAILABLE
            files = render_soffice(pptx_path, outdir)
        else:
            log(f"Unknown engine: {engine}")
            return EXIT_USAGE
    except Exception as exc:
        log(f"Render failed ({engine}): {exc}")
        return EXIT_RENDER_FAIL

    elapsed = round(time.monotonic() - start, 2)
    _emit_json({
        "engine": engine,
        "pages": len(files),
        "files": files,
        "seconds": elapsed,
    })
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
