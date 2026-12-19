"""Unit tests for skill/slidesmith-ppt-gen/scripts/validate_lite.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skill" / "slidesmith-ppt-gen" / "scripts" / "validate_lite.py"

sys.path.insert(0, str(SCRIPT_PATH.parent))
import validate_lite  # noqa: E402

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
</Types>
"""

PRESENTATION_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <p:sldIdLst>
    <p:sldId id="256" r:id="rId1"/>
  </p:sldIdLst>
</p:presentation>
"""

SLIDE1_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <p:cSld>
    <p:spTree>
      <p:sp>
        <p:spPr>
          <a:xfrm>
            <a:off x="0" y="0"/>
            <a:ext cx="914400" cy="914400"/>
          </a:xfrm>
        </p:spPr>
      </p:sp>
      <p:pic>
        <p:blipFill>
          <a:blip r:embed="rId2"/>
        </p:blipFill>
        <p:spPr>
          <a:xfrm>
            <a:off x="100" y="100"/>
            <a:ext cx="457200" cy="457200"/>
          </a:xfrm>
        </p:spPr>
      </p:pic>
    </p:spTree>
  </p:cSld>
</p:sld>
"""

SLIDE1_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/image1.png"/>
</Relationships>
"""

SLIDE_LAYOUT1_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>
"""

CHART1_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"/>
"""


def build_minimal_parts() -> dict[str, bytes | str]:
    return {
        "[Content_Types].xml": CONTENT_TYPES_XML,
        "ppt/presentation.xml": PRESENTATION_XML,
        "ppt/slides/slide1.xml": SLIDE1_XML,
        "ppt/slides/_rels/slide1.xml.rels": SLIDE1_RELS_XML,
        "ppt/slideLayouts/slideLayout1.xml": SLIDE_LAYOUT1_XML,
        "ppt/media/image1.png": b"\x89PNG\r\n\x1a\n",
    }


def write_pptx(path: Path, parts: dict[str, bytes | str]) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in parts.items():
            zf.writestr(name, content)
    return path


class TestValidateLite(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_valid_minimal_pptx_passes(self) -> None:
        pptx = write_pptx(self.tmp_dir / "valid.pptx", build_minimal_parts())
        issues = validate_lite.validate_pptx(pptx)
        self.assertEqual(issues, [])

        proc = self._run_cli(str(pptx))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "PASS 9 checks")

    def test_valid_pptx_with_chart_and_external_rel(self) -> None:
        parts = build_minimal_parts()
        parts["ppt/slides/slide1.xml"] = SLIDE1_XML.replace(
            "</p:spTree>",
            '<p:graphicFrame><p:xfrm><a:off x="0" y="0"/><a:ext cx="1000" cy="1000"/></p:xfrm>'
            '<a:graphic><a:graphicData><c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rId3"/></a:graphicData></a:graphic></p:graphicFrame></p:spTree>',
        )
        parts["ppt/slides/_rels/slide1.xml.rels"] = SLIDE1_RELS_XML.replace(
            "</Relationships>",
            '  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart1.xml"/>\n'
            '  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.com" TargetMode="External"/>\n'
            "</Relationships>",
        )
        parts["ppt/charts/chart1.xml"] = CHART1_XML
        pptx = write_pptx(self.tmp_dir / "valid_chart.pptx", parts)
        self.assertEqual(validate_lite.validate_pptx(pptx), [])

    def test_e_zip_corrupt_archive(self) -> None:
        bad = self.tmp_dir / "not_a_zip.pptx"
        bad.write_bytes(b"not a valid zip file")
        codes = [i.code for i in validate_lite.validate_pptx(bad)]
        self.assertIn("E_ZIP", codes)

    def test_e_ct_missing_or_undeclared(self) -> None:
        parts = build_minimal_parts()
        del parts["[Content_Types].xml"]
        pptx = write_pptx(self.tmp_dir / "no_ct.pptx", parts)
        self.assertIn("E_CT", [i.code for i in validate_lite.validate_pptx(pptx)])

        parts2 = build_minimal_parts()
        parts2["[Content_Types].xml"] = (
            '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'
        )
        pptx2 = write_pptx(self.tmp_dir / "empty_ct.pptx", parts2)
        self.assertIn("E_CT", [i.code for i in validate_lite.validate_pptx(pptx2)])

    def test_e_pres_missing_or_invalid_xml(self) -> None:
        parts = build_minimal_parts()
        parts["ppt/presentation.xml"] = "<p:presentation><broken"
        pptx = write_pptx(self.tmp_dir / "bad_pres.pptx", parts)
        self.assertIn("E_PRES", [i.code for i in validate_lite.validate_pptx(pptx)])

    def test_e_slide_xml_invalid(self) -> None:
        parts = build_minimal_parts()
        parts["ppt/slides/slide1.xml"] = "<p:sld><unclosed>"
        pptx = write_pptx(self.tmp_dir / "bad_slide.pptx", parts)
        self.assertIn("E_SLIDE_XML", [i.code for i in validate_lite.validate_pptx(pptx)])

    def test_e_slide_orphan_mismatch(self) -> None:
        parts = build_minimal_parts()
        parts["ppt/slides/slide2.xml"] = SLIDE1_XML
        parts["ppt/slides/_rels/slide2.xml.rels"] = SLIDE1_RELS_XML
        pptx = write_pptx(self.tmp_dir / "orphan_slide.pptx", parts)
        self.assertIn("E_SLIDE_ORPHAN", [i.code for i in validate_lite.validate_pptx(pptx)])

    def test_e_rel_missing(self) -> None:
        parts = build_minimal_parts()
        parts["ppt/slides/_rels/slide1.xml.rels"] = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>
"""
        pptx = write_pptx(self.tmp_dir / "missing_rel.pptx", parts)
        self.assertIn("E_REL_MISSING", [i.code for i in validate_lite.validate_pptx(pptx)])

    def test_e_rel_target_missing_file(self) -> None:
        parts = build_minimal_parts()
        del parts["ppt/media/image1.png"]
        pptx = write_pptx(self.tmp_dir / "missing_target.pptx", parts)
        self.assertIn("E_REL_TARGET", [i.code for i in validate_lite.validate_pptx(pptx)])

    def test_e_chart_missing_or_invalid_xml(self) -> None:
        parts = build_minimal_parts()
        parts["ppt/slides/_rels/slide1.xml.rels"] = SLIDE1_RELS_XML.replace(
            "</Relationships>",
            '  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart1.xml"/>\n'
            "</Relationships>",
        )
        parts["ppt/charts/chart1.xml"] = "<c:chartSpace><broken"
        pptx = write_pptx(self.tmp_dir / "bad_chart.pptx", parts)
        self.assertIn("E_CHART", [i.code for i in validate_lite.validate_pptx(pptx)])

    def test_e_ext_zero_or_negative(self) -> None:
        parts = build_minimal_parts()
        parts["ppt/slides/slide1.xml"] = SLIDE1_XML.replace(
            '<a:ext cx="914400" cy="914400"/>',
            '<a:ext cx="0" cy="-100"/>',
        )
        pptx = write_pptx(self.tmp_dir / "bad_ext.pptx", parts)
        self.assertIn("E_EXT", [i.code for i in validate_lite.validate_pptx(pptx)])

    def test_cli_quiet_and_exit_codes(self) -> None:
        valid_pptx = write_pptx(self.tmp_dir / "ok.pptx", build_minimal_parts())
        proc_ok = self._run_cli("--quiet", str(valid_pptx))
        self.assertEqual(proc_ok.returncode, 0)
        self.assertEqual(proc_ok.stdout, "")

        parts = build_minimal_parts()
        del parts["ppt/media/image1.png"]
        bad_pptx = write_pptx(self.tmp_dir / "fail.pptx", parts)
        proc_fail = self._run_cli("--quiet", str(bad_pptx))
        self.assertEqual(proc_fail.returncode, 1)
        self.assertIn("FAIL E_REL_TARGET:", proc_fail.stdout)
        self.assertIn("→", proc_fail.stdout)

        proc_usage = self._run_cli()
        self.assertEqual(proc_usage.returncode, 2)


if __name__ == "__main__":
    unittest.main()
