"""Exercise the public proofing command using only temporary, synthetic figures."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    import pymupdf as pdf
except ImportError:
    pdf = None

SCRIPT = Path(__file__).resolve().parents[1] / "skills/craftbot-figure/scripts/proof.py"
PT_PER_MM = 72 / 25.4


@unittest.skipIf(pdf is None, "Figure proofing requires PyMuPDF")
class FigureProofTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def figure(self, name, *labels, size=10, rotated=False):
        with pdf.open() as doc:
            for label in labels:
                page = doc.new_page(width=360, height=180)
                # Embed a font so strict mode can isolate size warnings.
                page.insert_font(fontname="TestFont", fontbuffer=pdf.Font("helv").buffer)
                page.insert_text((60, 60), label, fontname="TestFont", fontsize=size)
                if rotated:
                    page.set_cropbox(pdf.Rect(35, 10, 325, 150))
                    page.set_rotation(90)
            doc.save(self.root / name)

    def proof(self, target, width, *args, out="proof", status=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), target, "--out", out, "--width-mm", str(width), *args],
            cwd=self.root, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        if status != 2:
            return json.loads((self.root / out / "metrics.json").read_text(encoding="utf-8"))

    def test_pair_each_comparison_with_selected_page_at_print_width(self):
        self.figure("draft.pdf", "Unused", "Target")
        self.figure("old.pdf", "Earlier", "Unused")
        self.figure("a.pdf", "Alpha", size=4)
        self.figure("b.pdf", "Beta")
        reports = self.proof("draft.pdf", 89, "--page", "2", "--before", "old.pdf",
                             "--ref", "a.pdf", "--ref", "b.pdf", "--min-pt", "6", "--strict")
        self.assertEqual([r["page"] for r in reports], [2, 1, 1, 1])
        self.assertTrue(reports[2]["small"])  # Reference warnings don't fail the target.
        with pdf.open(self.root / "proof/compare.pdf") as doc:
            self.assertEqual(len(doc), 3)
            for page, label in zip(doc, ("Earlier", "Alpha", "Beta")):
                mid = page.rect.width / 2
                self.assertLess(page.search_for("Target")[0].x1, mid)
                self.assertGreater(page.search_for(label)[0].x0, mid)
                self.assertNotIn("Unused", page.get_text())
                # Measure the placed PDF forms, independently of the JSON report.
                forms = [pdf.Rect(box) for _, _, parent, box in page.get_xobjects() if parent == 0]
                self.assertEqual(len(forms), 2)
                for box in forms:
                    self.assertAlmostEqual(box.width / PT_PER_MM, 89, delta=0.01)
                ruler = page.get_drawings()[-1]["rect"]
                self.assertAlmostEqual(ruler.width / PT_PER_MM, 20, delta=0.01)

    def test_shrinking_lettering_fails_strict_mode(self):
        self.figure("draft.pdf", "Caption")
        args = ("--min-pt", "6", "--strict")
        full = self.proof("draft.pdf", 127, *args, out="full")[0]
        half = self.proof("draft.pdf", 63.5, *args, status=1)[0]
        self.assertEqual((full["smallest_pt"], half["smallest_pt"]), (10, 5))
        self.assertEqual(half["small"][0]["text"], "Caption")
        near = self.proof("draft.pdf", 76.08, *args, out="near", status=1)[0]
        self.assertEqual(near["smallest_pt"], 5.99)

    def test_small_panel_keeps_complete_print_scale(self):
        self.figure("panel.pdf", "Panel")
        self.proof("panel.pdf", 15)
        with pdf.open(self.root / "proof/compare.pdf") as doc:
            self.assertIn("100%", doc[0].get_text())
            self.assertAlmostEqual(pdf.Rect(doc[0].get_xobjects()[0][3]).width / PT_PER_MM,
                                   15, delta=0.01)

    def test_rotated_crop_uses_visible_page(self):
        self.figure("crop.pdf", "Visible", size=12, rotated=True)
        report = self.proof("crop.pdf", 127)[0]
        # Rotated CropBox is 140 x 290 pt, while the MediaBox is 180 x 360 pt.
        self.assertAlmostEqual(report["height_mm"], 127 * 290 / 140, delta=0.01)
        self.assertAlmostEqual(report["smallest_pt"], 12 * 360 / 140, delta=0.01)
        with pdf.open(self.root / "proof/compare.pdf") as doc:
            self.assertIn("Visible", doc[0].get_text())

    def test_raster_requires_manual_review_and_preserves_source_dpi(self):
        image = pdf.Pixmap(pdf.csRGB, pdf.IRect(0, 0, 600, 300), True)
        image.clear_with()
        image.set_rect(pdf.IRect(100, 100, 200, 200), (255, 0, 0, 255))
        image.save(self.root / "source.png")
        report = self.proof("source.png", 50.87, "--min-dpi", "300", "--strict", status=1)[0]
        self.assertIsNone(report["smallest_pt"])
        self.assertEqual(report["lowest_dpi"], 299.6)
        self.assertTrue(any("manually" in note for note in report["notes"]))
        self.assertTrue(any("dpi" in note for note in report["notes"]))
        color = pdf.Pixmap(str(self.root / "proof/color.png"))
        self.assertEqual(color.pixel(0, 0), (255, 255, 255))
        self.assertEqual(color.pixel(color.width // 4, color.height // 2), (255, 0, 0))

    def test_visible_annotation_is_included_in_review(self):
        with pdf.open() as doc:
            page = doc.new_page(width=360, height=180)
            page.add_freetext_annot(pdf.Rect(15, 20, 215, 85), "Margin note", fontsize=11)
            doc.save(self.root / "note.pdf")
        self.proof("note.pdf", 127)
        with pdf.open(self.root / "proof/compare.pdf") as doc:
            self.assertIn("Margin note", doc[0].get_text())

    def test_existing_output_is_untouched(self):
        self.figure("draft.pdf", "Target")
        output = self.root / "proof"
        output.mkdir()
        sentinel = output / "metrics.json"
        sentinel.write_bytes(b"previous review")
        self.proof("draft.pdf", 89, status=2)
        self.assertEqual(list(output.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_bytes(), b"previous review")


if __name__ == "__main__":
    unittest.main()
