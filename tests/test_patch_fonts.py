"""Unit tests for skill/slidesmith-ppt-gen/scripts/patch_fonts.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skill" / "slidesmith-ppt-gen" / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "patch_fonts.py"

sys.path.insert(0, str(SCRIPTS_DIR))
import patch_fonts  # noqa: E402
import validate_lite  # noqa: E402

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_C = "http://schemas.openxmlformats.org/drawingml/2006/chart"

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
  <Override PartName="/ppt/charts/chart1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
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

THEME1_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office Theme">
  <a:themeElements>
    <a:fontScheme name="Office">
      <a:majorFont>
        <a:latin typeface="Calibri Light"/>
        <a:ea typeface=""/>
        <a:cs typeface=""/>
        <a:font script="Hans" typeface="SimSun"/>
      </a:majorFont>
      <a:minorFont>
        <a:latin typeface="Calibri"/>
        <a:cs typeface=""/>
        <a:extLst/>
      </a:minorFont>
    </a:fontScheme>
  </a:themeElements>
</a:theme>
"""

SLIDE1_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <p:cSld>
    <p:spTree>
      <p:sp>
        <p:spPr>
          <a:xfrm><a:off x="0" y="0"/><a:ext cx="914400" cy="914400"/></a:xfrm>
        </p:spPr>
        <p:txBody>
          <a:lstStyle>
            <a:lvl1pPr>
              <a:defRPr sz="1800">
                <a:latin typeface="Arial"/>
                <a:extLst/>
              </a:defRPr>
            </a:lvl1pPr>
          </a:lstStyle>
          <a:p>
            <a:r>
              <a:rPr lang="zh-CN">
                <a:solidFill><a:srgbClr val="112233"/></a:solidFill>
                <a:latin typeface="Calibri"/>
                <a:sym typeface="Wingdings"/>
                <a:extLst/>
              </a:rPr>
              <a:t>Hello 世界</a:t>
            </a:r>
            <a:r>
              <a:rPr lang="en-US">
                <a:solidFill><a:srgbClr val="445566"/></a:solidFill>
                <a:hlinkClick r:id="rId9"/>
              </a:rPr>
              <a:t>Link</a:t>
            </a:r>
            <a:r>
              <a:rPr lang="ar-SA">
                <a:cs typeface="Tahoma"/>
                <a:rtl val="1"/>
              </a:rPr>
              <a:t>RTL</a:t>
            </a:r>
            <a:r>
              <a:rPr lang="en-US"/>
              <a:t>Bare</a:t>
            </a:r>
            <a:endParaRPr lang="zh-CN"/>
          </a:p>
        </p:txBody>
      </p:sp>
      <p:graphicFrame>
        <p:xfrm><a:off x="0" y="0"/><a:ext cx="914400" cy="914400"/></p:xfrm>
        <a:graphic>
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">
            <c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rId2"/>
          </a:graphicData>
        </a:graphic>
      </p:graphicFrame>
    </p:spTree>
  </p:cSld>
</p:sld>
"""

SLIDE1_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart1.xml"/>
  <Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.com" TargetMode="External"/>
</Relationships>
"""

SLIDE_LAYOUT1_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>
"""

CHART1_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"
              xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <c:chart>
    <c:title>
      <c:tx>
        <c:rich>
          <a:p>
            <a:pPr>
              <a:defRPr sz="1400">
                <a:latin typeface="Arial"/>
                <a:extLst/>
              </a:defRPr>
            </a:pPr>
            <a:r>
              <a:rPr lang="zh-CN"/>
              <a:t>图表标题</a:t>
            </a:r>
          </a:p>
        </c:rich>
      </c:tx>
    </c:title>
  </c:chart>
  <c:txPr>
    <a:bodyPr/>
    <a:lstStyle/>
    <a:p>
      <a:pPr>
        <a:defRPr sz="1000">
          <a:solidFill><a:srgbClr val="333333"/></a:solidFill>
          <a:latin typeface="Calibri"/>
          <a:extLst/>
        </a:defRPr>
      </a:pPr>
      <a:endParaRPr lang="zh-CN"/>
    </a:p>
  </c:txPr>
</c:chartSpace>
"""

PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\xde\xad\xbe\xef"


def build_sample_parts() -> dict[str, bytes | str]:
    return {
        "[Content_Types].xml": CONTENT_TYPES_XML,
        "ppt/presentation.xml": PRESENTATION_XML,
        "ppt/theme/theme1.xml": THEME1_XML,
        "ppt/slides/slide1.xml": SLIDE1_XML,
        "ppt/slides/_rels/slide1.xml.rels": SLIDE1_RELS_XML,
        "ppt/slideLayouts/slideLayout1.xml": SLIDE_LAYOUT1_XML,
        "ppt/charts/chart1.xml": CHART1_XML,
        "ppt/media/image1.png": PNG_BYTES,
    }


def write_pptx(path: Path, parts: dict[str, bytes | str]) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in parts.items():
            zf.writestr(name, content)
    return path


def local_names(elem: ET.Element) -> list[str]:
    return [child.tag.split("}", 1)[-1] for child in elem]


class TestPatchFonts(unittest.TestCase):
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

    def test_patches_theme_slides_and_charts_with_valid_schema_order(self) -> None:
        pptx = write_pptx(self.tmp_dir / "deck.pptx", build_sample_parts())
        stats = patch_fonts.patch_pptx(pptx, latin="Carlito", ea="Source Han Sans SC")

        self.assertEqual(stats.theme, 1)
        self.assertEqual(stats.slides, 1)
        self.assertEqual(stats.charts, 1)
        # slide1: 1 defRPr + 4 rPr + 1 endParaRPr = 6; chart1 c:txPr: 1 defRPr + 1 endParaRPr = 2
        self.assertEqual(stats.runs, 8)
        self.assertEqual(validate_lite.validate_pptx(pptx), [])

        with zipfile.ZipFile(pptx, "r") as zf:
            theme_xml = zf.read("ppt/theme/theme1.xml").decode("utf-8")
            slide_xml = zf.read("ppt/slides/slide1.xml").decode("utf-8")
            chart_xml = zf.read("ppt/charts/chart1.xml").decode("utf-8")
            media_bytes = zf.read("ppt/media/image1.png")

        # Prefix fidelity: no ns0: pollution and original prefixes remain.
        for name, xml_text in (("theme1", theme_xml), ("slide1", slide_xml), ("chart1", chart_xml)):
            self.assertNotIn("ns0:", xml_text, msg=f"ns0: found in {name}")
        self.assertIn("<a:theme ", theme_xml)
        self.assertIn("<p:sld ", slide_xml)
        self.assertIn("<c:chartSpace ", chart_xml)

        # Binary member preserved byte-for-byte.
        self.assertEqual(media_bytes, PNG_BYTES)

        # Verify theme majorFont and minorFont.
        theme_root = ET.fromstring(theme_xml)
        major = theme_root.find(f".//{{{NS_A}}}majorFont")
        minor = theme_root.find(f".//{{{NS_A}}}minorFont")
        assert major is not None and minor is not None
        self.assertEqual(local_names(major), ["latin", "ea", "cs", "font"])
        self.assertEqual(local_names(minor), ["latin", "ea", "cs", "extLst"])
        for container in (major, minor):
            self.assertEqual(container.find(f"{{{NS_A}}}latin").attrib["typeface"], "Carlito")
            self.assertEqual(container.find(f"{{{NS_A}}}ea").attrib["typeface"], "Source Han Sans SC")

        # Verify slide1 defRPr, rPr variants, and endParaRPr ordering.
        slide_root = ET.fromstring(slide_xml)
        def_rpr = slide_root.find(f".//{{{NS_A}}}lvl1pPr/{{{NS_A}}}defRPr")
        assert def_rpr is not None
        self.assertEqual(local_names(def_rpr), ["latin", "ea", "extLst"])

        rprs = slide_root.findall(f".//{{{NS_A}}}rPr")
        self.assertEqual(len(rprs), 4)
        self.assertEqual(local_names(rprs[0]), ["solidFill", "latin", "ea", "sym", "extLst"])
        self.assertEqual(local_names(rprs[1]), ["solidFill", "latin", "ea", "hlinkClick"])
        self.assertEqual(local_names(rprs[2]), ["latin", "ea", "cs", "rtl"])
        self.assertEqual(local_names(rprs[3]), ["latin", "ea"])

        end_para = slide_root.find(f".//{{{NS_A}}}endParaRPr")
        assert end_para is not None
        self.assertEqual(local_names(end_para), ["latin", "ea"])

        for elem in [def_rpr, *rprs, end_para]:
            self.assertEqual(elem.find(f"{{{NS_A}}}latin").attrib["typeface"], "Carlito")
            self.assertEqual(elem.find(f"{{{NS_A}}}ea").attrib["typeface"], "Source Han Sans SC")

        # Verify chart1 <c:txPr> defRPr and endParaRPr.
        chart_root = ET.fromstring(chart_xml)
        tx_pr = chart_root.find(f".//{{{NS_C}}}txPr")
        assert tx_pr is not None
        chart_def_rpr = tx_pr.find(f".//{{{NS_A}}}defRPr")
        chart_end_para = tx_pr.find(f".//{{{NS_A}}}endParaRPr")
        assert chart_def_rpr is not None and chart_end_para is not None
        self.assertEqual(local_names(chart_def_rpr), ["solidFill", "latin", "ea", "extLst"])
        self.assertEqual(local_names(chart_end_para), ["latin", "ea"])
        self.assertEqual(chart_def_rpr.find(f"{{{NS_A}}}ea").attrib["typeface"], "Source Han Sans SC")
        self.assertEqual(chart_end_para.find(f"{{{NS_A}}}latin").attrib["typeface"], "Carlito")

    def test_idempotency_running_twice_produces_identical_output(self) -> None:
        pptx = write_pptx(self.tmp_dir / "idem.pptx", build_sample_parts())
        patch_fonts.patch_pptx(pptx, latin="Carlito", ea="Source Han Sans SC")
        with zipfile.ZipFile(pptx, "r") as zf:
            first_pass = {name: zf.read(name) for name in zf.namelist()}

        patch_fonts.patch_pptx(pptx, latin="Carlito", ea="Source Han Sans SC")
        with zipfile.ZipFile(pptx, "r") as zf:
            second_pass = {name: zf.read(name) for name in zf.namelist()}

        self.assertEqual(first_pass, second_pass)

    def test_empty_slide_with_no_runs_succeeds(self) -> None:
        parts = {
            "[Content_Types].xml": CONTENT_TYPES_XML,
            "ppt/presentation.xml": PRESENTATION_XML,
            "ppt/slides/slide1.xml": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
                "<p:cSld><p:spTree/></p:cSld></p:sld>"
            ),
        }
        pptx = write_pptx(self.tmp_dir / "empty.pptx", parts)
        res = self._run_cli(str(pptx), "--latin", "Carlito", "--ea", "Source Han Sans SC")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertEqual(res.stdout.strip(), "patched: theme=0 slides=1 charts=0 runs=0")

    def test_cli_output_flag_and_exit_codes(self) -> None:
        pptx = write_pptx(self.tmp_dir / "in.pptx", build_sample_parts())
        original_bytes = pptx.read_bytes()
        out_pptx = self.tmp_dir / "out.pptx"

        res = self._run_cli(
            str(pptx),
            "--latin",
            "Carlito",
            "--ea",
            "Source Han Sans SC",
            "--output",
            str(out_pptx),
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertEqual(res.stdout.strip(), "patched: theme=1 slides=1 charts=1 runs=8")
        self.assertEqual(pptx.read_bytes(), original_bytes)
        self.assertTrue(out_pptx.is_file())

        # Exit code 1 on missing file and corrupt zip.
        missing = self._run_cli(str(self.tmp_dir / "nope.pptx"), "--latin", "A", "--ea", "B")
        self.assertEqual(missing.returncode, 1)

        corrupt = self.tmp_dir / "bad.pptx"
        corrupt.write_bytes(b"not a zip")
        bad_zip = self._run_cli(str(corrupt), "--latin", "A", "--ea", "B")
        self.assertEqual(bad_zip.returncode, 1)

        # Exit code 2 on usage errors.
        no_args = self._run_cli(str(pptx))
        self.assertEqual(no_args.returncode, 2)
        empty_font = self._run_cli(str(pptx), "--latin", "  ", "--ea", "B")
        self.assertEqual(empty_font.returncode, 2)


if __name__ == "__main__":
    unittest.main()
