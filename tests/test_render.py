"""Unit and integration tests for skill/slidesmith-ppt-gen/scripts/render.py."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skill" / "slidesmith-ppt-gen" / "scripts" / "render.py"
TESTS_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(SCRIPT_PATH.parent))
sys.path.insert(0, str(TESTS_DIR))
import render  # noqa: E402
from test_validate_lite import build_minimal_parts, write_pptx  # noqa: E402

PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def build_renderable_two_slide_parts() -> dict[str, bytes | str]:
    """Build a minimal 2-slide .pptx archive that LibreOffice can load and export."""
    slide_body = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
        ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
        ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        "<p:grpSpPr/>"
        "</p:spTree></p:cSld></p:sld>"
    )
    slide_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        "</Relationships>"
    )
    return {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '<Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/slides/slide2.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
            '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
            "</Relationships>"
        ),
        "ppt/presentation.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
            ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            '<p:sldIdLst><p:sldId id="256" r:id="rId2"/><p:sldId id="257" r:id="rId3"/></p:sldIdLst>'
            '<p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/>'
            "</p:presentation>"
        ),
        "ppt/_rels/presentation.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>'
            "</Relationships>"
        ),
        "ppt/slideMasters/slideMaster1.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sldMaster xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
            ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
            ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            "<p:cSld><p:spTree>"
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            "<p:grpSpPr/>"
            "</p:spTree></p:cSld>"
            '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
            "</p:sldMaster>"
        ),
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
            "</Relationships>"
        ),
        "ppt/slideLayouts/slideLayout1.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sldLayout xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
            ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
            ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            "<p:cSld><p:spTree>"
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            "<p:grpSpPr/>"
            "</p:spTree></p:cSld></p:sldLayout>"
        ),
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
            "</Relationships>"
        ),
        "ppt/slides/slide1.xml": slide_body,
        "ppt/slides/_rels/slide1.xml.rels": slide_rels,
        "ppt/slides/slide2.xml": slide_body,
        "ppt/slides/_rels/slide2.xml.rels": slide_rels,
    }


def _make_executable(path: Path, script: str) -> Path:
    path.write_text(script, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


class TestRenderProbesAndRouting(unittest.TestCase):
    def test_probes_return_false_on_non_matching_platform(self) -> None:
        if sys.platform != "win32":
            self.assertFalse(render.probe_office_com())
        if sys.platform != "darwin":
            self.assertFalse(render.probe_osascript())

    def test_m3_placeholders_raise_runtime_error(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "engine scheduled for M3"):
            render.render_office_com(Path("deck.pptx"), Path("out"))
        with self.assertRaisesRegex(RuntimeError, "engine scheduled for M3"):
            render.render_osascript(Path("deck.pptx"), Path("out"))

    def test_resolve_auto_engine_branches(self) -> None:
        with mock.patch.object(sys, "platform", "win32"):
            with mock.patch.object(render, "probe_office_com", return_value=True):
                self.assertEqual(render.resolve_auto_engine(), "office_com")
            with mock.patch.object(render, "probe_office_com", return_value=False):
                with mock.patch.object(render, "probe_soffice", return_value=True):
                    self.assertEqual(render.resolve_auto_engine(), "soffice")
                with mock.patch.object(render, "probe_soffice", return_value=False):
                    self.assertEqual(render.resolve_auto_engine(), "none")

        with mock.patch.object(sys, "platform", "darwin"):
            with mock.patch.object(render, "probe_osascript", return_value=True):
                self.assertEqual(render.resolve_auto_engine(), "osascript")
            with mock.patch.object(render, "probe_osascript", return_value=False):
                with mock.patch.object(render, "probe_soffice", return_value=False):
                    self.assertEqual(render.resolve_auto_engine(), "none")


class TestRenderCLIWithFakeBinaries(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.bin_dir = self.tmp_dir / "bin"
        self.bin_dir.mkdir()
        self.outdir = self.tmp_dir / "out"
        self.pptx = write_pptx(self.tmp_dir / "deck.pptx", build_minimal_parts())

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_cli(self, *args: str, path_override: str | None = None) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        if path_override is not None:
            env["PATH"] = path_override
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def _install_fake_soffice_and_pdftoppm(self, page_count: int = 1) -> Path:
        args_log = self.tmp_dir / "soffice_args.txt"
        _make_executable(
            self.bin_dir / "soffice",
            f"""#!/usr/bin/env sh
echo "$*" > "{args_log}"
outdir=""
prev=""
for a in "$@"; do
  if [ "$prev" = "--outdir" ]; then
    outdir="$a"
  fi
  prev="$a"
done
touch "$outdir/deck.pdf"
""",
        )
        _make_executable(
            self.bin_dir / "pdftoppm",
            f"""#!/usr/bin/env sh
prefix="$5"
i=1
while [ "$i" -le {page_count} ]; do
  printf '\\211PNG\\r\\n\\032\\n' > "${{prefix}}-${{i}}.png"
  i=$((i + 1))
done
""",
        )
        return args_log

    def test_engine_none_exits_zero_with_warning_json(self) -> None:
        proc = self._run_cli(str(self.pptx), "--engine", "none")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(data, {"engine": "none", "warning": "visual QA skipped (renderer=none)"})

    def test_auto_degrades_to_none_when_no_binaries(self) -> None:
        empty_bin = self.tmp_dir / "empty_bin"
        empty_bin.mkdir()
        proc = self._run_cli(str(self.pptx), "--engine", "auto", path_override=str(empty_bin))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(data["engine"], "none")
        self.assertIn("warning", data)

    def test_explicit_soffice_unavailable_exits_3(self) -> None:
        empty_bin = self.tmp_dir / "empty_bin"
        empty_bin.mkdir()
        proc = self._run_cli(str(self.pptx), "--engine", "soffice", path_override=str(empty_bin))
        self.assertEqual(proc.returncode, 3)

    def test_fake_soffice_auto_routing_and_isolation_flags(self) -> None:
        args_log = self._install_fake_soffice_and_pdftoppm(page_count=1)
        proc = self._run_cli(
            str(self.pptx),
            "--outdir",
            str(self.outdir),
            "--engine",
            "auto",
            path_override=f"{self.bin_dir}:/bin:/usr/bin",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(data["engine"], "soffice")
        self.assertEqual(data["pages"], 1)
        self.assertEqual(data["files"], ["page-01.png"])
        self.assertTrue((self.outdir / "page-01.png").is_file())

        recorded = args_log.read_text(encoding="utf-8")
        self.assertIn("--headless", recorded)
        self.assertIn("-env:UserInstallation=file://", recorded)
        self.assertRegex(proc.stderr, r"\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\]")

    def test_page_count_mismatch_exits_1(self) -> None:
        self._install_fake_soffice_and_pdftoppm(page_count=2)
        proc = self._run_cli(
            str(self.pptx),
            "--outdir",
            str(self.outdir),
            "--engine",
            "soffice",
            path_override=f"{self.bin_dir}:/bin:/usr/bin",
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("Page count mismatch", proc.stderr)

    def test_timeout_retry_once_succeeds_on_second_attempt(self) -> None:
        marker = self.tmp_dir / "attempt1.done"
        _make_executable(
            self.bin_dir / "soffice",
            f"""#!/usr/bin/env sh
if [ ! -f "{marker}" ]; then
  touch "{marker}"
  sleep 1
fi
outdir=""
prev=""
for a in "$@"; do
  if [ "$prev" = "--outdir" ]; then
    outdir="$a"
  fi
  prev="$a"
done
touch "$outdir/deck.pdf"
""",
        )
        _make_executable(
            self.bin_dir / "pdftoppm",
            """#!/usr/bin/env sh
printf '\\211PNG\\r\\n\\032\\n' > "$5-1.png"
""",
        )
        with mock.patch.dict(os.environ, {"PATH": f"{self.bin_dir}:/bin:/usr/bin"}):
            files = render.render_soffice(self.pptx, self.outdir, timeout=0.2)
        self.assertEqual(files, ["page-01.png"])

    def test_missing_pptx_exits_1_and_bad_flag_exits_2(self) -> None:
        proc_missing = self._run_cli(str(self.tmp_dir / "nope.pptx"), "--engine", "soffice")
        self.assertEqual(proc_missing.returncode, 1)
        proc_usage = self._run_cli(str(self.pptx), "--engine", "invalid_engine")
        self.assertEqual(proc_usage.returncode, 2)


@unittest.skipUnless(
    shutil.which("soffice") and shutil.which("pdftoppm"),
    "Real soffice and pdftoppm required",
)
class TestRenderRealSoffice(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_real_soffice_renders_all_slides(self) -> None:
        pptx = write_pptx(self.tmp_dir / "real_deck.pptx", build_renderable_two_slide_parts())
        outdir = self.tmp_dir / "pages"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), str(pptx), "--outdir", str(outdir), "--engine", "soffice"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(data["engine"], "soffice")
        self.assertEqual(data["pages"], 2)
        self.assertEqual(data["files"], ["page-01.png", "page-02.png"])
        for fname in data["files"]:
            png_path = outdir / fname
            self.assertTrue(png_path.is_file())
            raw = png_path.read_bytes()
            self.assertTrue(raw.startswith(PNG_HEADER))
            self.assertGreater(len(raw), 100)


if __name__ == "__main__":
    unittest.main()
