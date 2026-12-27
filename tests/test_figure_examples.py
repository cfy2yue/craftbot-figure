"""Offline regression checks for the worked examples and skill installation."""
from math import dist
import json
import shutil
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples" / "craftbot-figure"
SCRIPT = EX / "draw.py"
sys.path.insert(0, str(EX))
try:
    import fold
    import harness
    import spatial
    import shoal
finally:
    sys.path.pop(0)


def xml(source):
    return ET.parse(source).getroot()


def run(script, *args, env=None):
    return subprocess.run([sys.executable, "-B", str(script), *map(str, args)], env=env,
                          capture_output=True, text=True)


class LayeredGeneration(unittest.TestCase):
    checker = ROOT / "skills/craftbot-figure/scripts/check_layers.py"

    def test_recorded_files_match_and_changes_propagate(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "layered"
            shutil.copytree(EX / "layered", folder)
            log = folder / "lineage.json"
            original = run(self.checker, log)
            self.assertEqual(original.returncode, 0, original.stderr + original.stdout)
            (folder / "profile.txt").write_text("new prompt", encoding="utf-8")
            edited = run(self.checker, log)
            self.assertEqual(edited.returncode, 1)
            self.assertIn("profile.png - prompt changed", edited.stdout)
            self.assertIn("block-profile.png - check upstream profile.png", edited.stdout)
            self.assertIn("figure-v1.png - check upstream block-profile.png", edited.stdout)
            self.assertIn("figure.png - check upstream figure-v1.png", edited.stdout)
            self.assertNotIn("tissue.png -", edited.stdout)

    def test_saved_as_new_name_requires_reconnection(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "layered"
            shutil.copytree(EX / "layered", folder)
            log = folder / "lineage.json"
            spec = json.loads(log.read_text(encoding="utf-8"))
            step = next(s for s in spec["steps"] if s["image"] == "profile.png")
            shutil.copyfile(folder / "profile.png", folder / "profile-v2.png")
            spec["steps"].append(dict(step, image="profile-v2.png"))
            spec["required_assets"] = ["profile-v2.png"]
            spec["final"] = "figure.png"
            log.write_text(json.dumps(spec), encoding="utf-8")
            outcome = run(self.checker, log)
            self.assertEqual(outcome.returncode, 1)
            self.assertIn("figure.png - not using selected profile-v2.png", outcome.stdout)

    def test_missing_block_cannot_masquerade_as_complete(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            spec = json.loads((EX / "layered/lineage.json").read_text(encoding="utf-8"))
            step = next(s for s in spec["steps"] if s["image"] == "figure.png")
            step["inputs"] = ["cell.png"]
            fake = folder / "lineage.json"
            fake.write_text(json.dumps(spec), encoding="utf-8")
            result = run(self.checker, fake)
            self.assertEqual(result.returncode, 2)
            self.assertIn("missing block input", result.stderr)


class FigureExamples(unittest.TestCase):
    def test_distances_and_residue_indices(self):
        self.assertEqual(list(fold.XYZ), list(range(1, 77)))
        self.assertEqual(fold.SEQ, "MQIFVKTLTGKTITLEVEPSDTIENVKAKIQDKEGIPPDQQRLIFAGKQLEDGRTLSDYNIQKESTLHLVLRLRGG")
        self.assertEqual((fold.I, fold.J), (5, 67))
        self.assertAlmostEqual(dist(fold.XYZ[5], fold.XYZ[67]), 4.8610905155)
        self.assertEqual(fold.J - fold.I, 62)
        for stem in ["fold", "fold-narrow"]:
            pic = xml(EX / "figures" / (stem + ".svg"))
            labels = list(pic.itertext())
            self.assertTrue({"4.86 Å", "62 positions apart", "Val5", "Leu67"} <= set(labels))
            cells = pic.find(".//*[@id='pairwise-distances']")
            self.assertEqual(sum(p.attrib["d"].count("M") for p in cells), 76 ** 2)
            # The two rings are concentric strokes at ONE location.
            dots = pic.find(".//*[@id='distance-map']").findall("{*}circle")
            self.assertEqual({(d.get("cx"), d.get("cy")) for d in dots}, {("1213", "118")})

    def test_local_update_and_collective_order(self):
        states = shoal.simulate()
        self.assertEqual(len(states), 13)
        self.assertEqual(len(states[0][0]), 64)
        p, u = states[0]
        local = shoal.local_groups(p)[shoal.FOCAL]
        self.assertEqual(set(local), {4, 10, 29, 39, 54})
        combined = sum(u[j] for j in local)
        after = states[1][1][shoal.FOCAL]
        self.assertAlmostEqual(after, combined / abs(combined))
        self.assertAlmostEqual(shoal.direction(after/u[shoal.FOCAL]), 114.9734, places=3)
        self.assertAlmostEqual(shoal.order(states[0]), 0.16815647)
        self.assertAlmostEqual(shoal.order(states[-1]), 0.96999385)
        for positions, directions in states:
            self.assertEqual(len(positions), 64)
            self.assertTrue(all(abs(abs(v) - 1) < 1e-10 for v in directions))
            self.assertTrue(all(0 <= p.real < shoal.W and 0 <= p.imag < shoal.H for p in positions))

    def test_spatial_example(self):
        points = spatial.centres()
        self.assertEqual(len(set(points)), 392)
        nearest = sorted(range(1, len(points)), key=lambda i: dist(points[0], points[i]))
        self.assertEqual(set(nearest[:6]), set(range(1, 7)))
        observed = spatial.COUNTS[spatial.TARGET]
        self.assertEqual(observed, [0, 2, 4, 1, 3, 2, None])
        self.assertEqual(sum(observed[:-1]) / 6, spatial.BASELINE)
        self.assertEqual(spatial.BASELINE, 2)

    def test_scoring_key_does_not_change_the_trace(self):
        trace, answer = harness.trace()
        self.assertEqual(answer, "D17")
        self.assertIn("Exact match", harness.scoring(answer))
        with patch.object(harness, "HELD_OUT_ID", "D09"):
            self.assertEqual(harness.trace(), (trace, answer))
            self.assertIn("Mismatch", harness.scoring(answer))

    def test_rebuild_and_keep_previous_files(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "proof"
            result = run(SCRIPT, "--out", dest, "--parts")
            self.assertEqual(result.returncode, 0, result.stderr)
            shipped = sorted((EX / "figures").glob("*.svg"))
            self.assertEqual([x.name for x in shipped], sorted(x.name for x in dest.glob("*.svg")))
            for ref in shipped:
                built = dest / ref.name
                # Floating-point lighting can differ slightly between platforms.
                a, b = xml(ref), xml(built)
                self.assertEqual(a.get("viewBox"), b.get("viewBox"))
                self.assertEqual(a.get("width"), "89mm" if ref.stem.endswith("-narrow") else "180mm")
                self.assertEqual([node.text for node in a.findall(".//{*}text")],
                                 [node.text for node in b.findall(".//{*}text")])
                self.assertTrue(a.findall(".//{*}text"))
                self.assertFalse(a.findall(".//{*}image"))
                self.assertFalse(a.findall(".//{*}script"))
                ids = [node.get("id") for node in b.iter() if node.get("id")]
                self.assertEqual(len(ids), len(set(ids)))
            self.assertGreaterEqual(float(xml(dest / "fold/distances.svg").get("height")[:-2]), 73)
            self.assertEqual(len(xml(dest / "spatial/neighbours.svg").findall(".//{*}text")), 10)
            self.assertTrue((dest / "harness/scoring.svg").exists())
            self.assertTrue((dest / "elements/ubiquitin.svg").exists())
            sentinel = dest / "fold.svg"
            sentinel.write_text("keep", encoding="utf-8")
            self.assertEqual(run(SCRIPT, "--out", dest).returncode, 2)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")

    def test_install_twice_does_not_replace_edits(self):
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ, CODEX_HOME=temp)
            result = run(ROOT / "install.py", "craftbot-figure", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            installed = Path(temp) / "skills" / "craftbot-figure"
            self.assertTrue((installed / "scripts/proof.py").is_file())
            self.assertTrue((installed / "references/prompt.md").is_file())
            skill = installed / "SKILL.md"
            self.assertIn("name: craftbot-figure", skill.read_text(encoding="utf-8"))
            skill.write_text("my edits", encoding="utf-8")
            result = run(ROOT / "install.py", "craftbot-figure", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(skill.read_text(encoding="utf-8"), "my edits")


if __name__ == "__main__":
    unittest.main()
