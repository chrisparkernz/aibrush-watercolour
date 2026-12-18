"""Exercise the published painting instructions on actual sheets."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from кисть import Кисть, Pigment, Watercolour

ROOT = Path(__file__).resolve().parents[1]
BLUE = Pigment((39, 88, 145), granulation=.22, staining=.19)
PATH = [(24, 48, 1), (136, 48, 1)]
ROUND = Кисть(форма="круглая", ширина=24, шаг=2.08, клочки=.54,
              запас=64, отставание=.16, сухость=.04)


class GuideTests(unittest.TestCase):
    def test_run_the_guide_and_resume_its_damp_wash(self):
        guide = (ROOT / "WATERCOLOUR.md").read_text(encoding="utf-8")
        blocks = re.findall(r"^```python\n(.*?)^```", guide, re.MULTILINE | re.DOTALL)
        with tempfile.TemporaryDirectory() as folder:
            def run_example(block):
                return subprocess.check_output(
                    [sys.executable, "-c", block], cwd=folder, text=True,
                    env={**os.environ, "PYTHONPATH": str(ROOT / "движок")})

            output = "".join(run_example(block) for block in blocks)
            page = Watercolour.load(Path(folder) / "damp.npz")
            self.assertTrue(page.water.any())
            self.assertTrue(page.moisture.any())
            page.dry()
            with Image.open(Path(folder) / "pull.png") as image:
                # The clean downward stroke carries blue beyond the original wash.
                region = np.s_[198:233, 308:380, 0]
                self.assertLess(np.asarray(image)[region].mean(), page.image()[region].mean())
            page.stroke([(232, 65), (350, 269)], (220, 104, 29), Кисть(форма="круглая", ширина=90), load=.55)
            page.dry()
            with Image.open(Path(folder) / "glaze.png") as image:
                np.testing.assert_allclose(np.asarray(image), page.image(), atol=1)

            rows = output.splitlines()
            readings = {key: float(value) for key, value, unit in
                        (row.split() for row in rows) if unit == "%"}
            for name, value in [("dry", 0), ("damp", 3), ("wet", 12)]:
                self.assertEqual(round(readings[name]), value)
                with Image.open(Path(folder) / (name + ".png")) as image:
                    image.verify()

    def test_edge_spread_for_the_three_paper_settings(self):
        for seed in (42, 44, 68):
            for water, low, high in [(0, 0, .01), (.37, 2, 4), (.74, 10, 14)]:
                with self.subTest(seed=seed, wetness=water):
                    page = Watercolour(160, 96, seed=seed, roughness=.46)
                    page.wet(water)
                    page.stroke(PATH, BLUE, ROUND, load=.57, water=.28, seed=2)
                    initial = page.amount(BLUE)
                    page.dry()
                    final = page.amount(BLUE)
                    np.testing.assert_allclose(final.sum(), initial.sum(), rtol=1e-6)
                    spread = 100 * final[initial == 0].sum() / initial.sum()
                    self.assertGreaterEqual(spread, low)
                    self.assertLess(spread, high)

    def test_lifting_as_the_wash_dries(self):
        removed = []
        for ticks in (0, 10, 20, 30, 40):
            page = Watercolour(160, 96, seed=42, roughness=.46)
            page.wash(BLUE, load=.45, water=.8)
            page.step(ticks)
            removed.append(page.lift(PATH, ROUND, strength=.85, seed=2))
        self.assertTrue(all(a > b for a, b in zip(removed, removed[1:])))
        self.assertAlmostEqual(removed[1] / removed[0], .81, delta=.02)
        self.assertAlmostEqual(removed[2] / removed[0], .18, delta=.02)
        self.assertEqual(removed[-1], 0)
        page.stroke(PATH, None, ROUND, water=.75, seed=2)
        self.assertGreater(page.lift(PATH, ROUND, strength=.85, seed=2), 0)

    def test_preview_and_export_leave_wet_mixes_and_next_contact_unchanged(self):
        def start():
            page = Watercolour(132, 88, seed=75)
            page.wet(.64)
            page.wash(BLUE, (11, 20, 97, 60), load=.43, water=.12)
            page.step(6)
            return page

        inspected, direct = start(), start()
        with tempfile.TemporaryDirectory() as folder:
            inspected.image().fill(0)
            inspected.png(Path(folder) / "wet.png")
        np.testing.assert_array_equal(inspected.water, direct.water)
        np.testing.assert_array_equal(inspected.moisture, direct.moisture)
        for page in (inspected, direct):
            page.stroke([(62, 5), (67, 80)], (178, 70, 29), ROUND)
            page.dry()
        np.testing.assert_array_equal(inspected.amount(BLUE), direct.amount(BLUE))
        np.testing.assert_array_equal(inspected.image(), direct.image())
