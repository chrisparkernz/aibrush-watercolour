"""How an artist can work with water, pigment and an existing AIbrush brush."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from кисть import Кисть, Холст, жест, нажим_вдоль, тычок, Pigment, Watercolour

BLUE = Pigment((32, 72, 150), granulation=0.1, staining=0.3)
YELLOW = Pigment((236, 171, 30), staining=1)
PATCH = (30, 20, 66, 52)


def sheet(**kwargs):
    return Watercolour(96, 72, seed=713, **kwargs)


def round_brush(width=14):
    return Кисть(форма="круглая", ширина=width)


class WaterTests(unittest.TestCase):
    def test_rgb_measurement_matches_default_pigment_after_drying(self):
        page = sheet()
        rgb = (55, 82, 146)
        page.stroke([(15, 20), (77, 55)], rgb, round_brush())
        page.wash(rgb, PATCH, load=.2)
        page.drop(40, 26, 11, pigment=rgb)
        before = page.amount(Pigment(rgb))
        self.assertGreater(before.sum(), 0)
        np.testing.assert_array_equal(page.amount(rgb), before)
        page.dry()
        np.testing.assert_array_equal(page.amount(list(rgb)), page.amount(Pigment(rgb)))
        self.assertFalse(page.amount(Pigment(rgb, granulation=1)).any())

    def test_invalid_rgb_does_not_look_like_absent_colour(self):
        with self.assertRaises(ValueError):
            sheet().amount((300, 0, 0))

    def test_drop_on_damp_wash_moves_colour_outwards_and_keeps_the_total(self):
        page = sheet(roughness=0)
        page.wash(BLUE, water=.75)
        page.step(8)
        page.drop(48, 36, 12)
        self.assertGreater(page.water[36, 48], page.water[36, 59])
        page.dry()
        field = page.amount(BLUE)
        self.assertGreater(field[36, 58:66].max(), field[36, 50] + .06)
        self.assertAlmostEqual(field.sum(dtype=float), 96 * 72 * .5, delta=.002)

    def test_lifting_a_dried_stain_without_rewetting_removes_nothing(self):
        page = sheet()
        page.wash(YELLOW)
        page.dry()
        self.assertEqual(page.lift([(45, 36)], round_brush()), 0.)

    def test_only_connected_water_can_carry_pigment(self):
        page = sheet()
        page.wash(BLUE, (5, 10, 41, 60), water=.85)
        page.wet(.85, (54, 10, 88, 60))
        page.dry()
        self.assertFalse(page.amount(BLUE)[:, 54:].any())

    def test_even_non_granulating_wash_stays_quiet_on_cold_press_paper(self):
        page = sheet()
        ink = Pigment(BLUE.rgb, granulation=0)
        page.wash(ink, load=.5)
        page.dry()
        self.assertLess(page.amount(ink)[8:-8, 8:-8].std(), .029)

    def test_saturated_sheet_softens_a_six_pixel_strip_past_the_brush_edge(self):
        page = sheet(roughness=0)
        page.wet(.86)
        page.wash(BLUE, PATCH, water=.35)
        page.dry()
        self.assertGreater(page.amount(BLUE)[36, 24], .025)

    def test_stroke_without_free_water_skips_hollows_on_rough_paper(self):
        page = sheet(roughness=1)
        page.stroke([(5, 36, 1), (89, 36, 1)], BLUE, round_brush(26), water=0)
        centre = np.s_[30:42, 24:72]
        self.assertFalse(page.water.any())
        self.assertGreater(np.corrcoef(page.amount(BLUE)[centre].ravel(),
                                       page.tooth[centre].ravel())[0, 1], .65)

    def test_clean_water_soaks_in_and_evaporates_without_staining(self):
        page = sheet()
        before = page.image()
        page.wet(0.9, PATCH)
        water = page.water.sum()
        page.step(4)
        self.assertGreater(page.moisture.sum(), 0)
        self.assertLess((page.water + page.moisture).sum(), water)
        page.dry()
        self.assertFalse(np.any(page.moisture + page.water))
        np.testing.assert_array_equal(page.image(), before)

    def test_paint_travels_further_across_wet_paper(self):
        def outside(prewet):
            page = sheet()
            if prewet:
                page.wet(0.72)
            page.wash(BLUE, PATCH, water=0.55)
            page.dry()
            return page.amount(BLUE)[:, :28].sum()
        self.assertGreater(outside(True), outside(False) + 1)

    def test_no_creation_or_loss_of_pigment_even_at_sheet_boundaries(self):
        page = sheet()
        page.wash(BLUE, (0, 0, 36, 30), load=0.6)
        page.wash(YELLOW, (18, 0, 56, 20), load=0.4)
        for n in [1, 12, 45]:
            page.step(n)
            for ink, mass in [(BLUE, 648), (YELLOW, 304)]:
                self.assertAlmostEqual(page.amount(ink).sum(dtype=float), mass, delta=0.002)
                self.assertGreaterEqual(page.amount(ink).min(), 0)
                self.assertGreaterEqual(page.water.min(), 0)
        self.assertFalse(page.amount(BLUE)[:, -1].any())

    def test_drying_leaves_a_darker_boundary_that_stays_put(self):
        page = sheet(roughness=0)
        page.wash(BLUE, PATCH)
        page.dry()
        profile = page.amount(BLUE)[36]
        self.assertGreater(profile[28:34].max(), 1.1 * profile[48])
        before = page.image()
        page.step(12)
        np.testing.assert_array_equal(page.image(), before)

    def test_fresh_water_pushes_damp_colour_into_a_backrun(self):
        page = sheet(roughness=0)
        page.wash(BLUE, water=0.65)
        page.step(7)
        page.wet(0.95, (39, 27, 57, 45))
        page.dry()
        row = page.amount(BLUE)[36]
        self.assertLess(row[42], row[22] * 0.96)
        self.assertGreater(row[29:40].max(), row[22] * 1.05)

    def test_granulating_pigment_separates_in_the_tooth_of_the_paper(self):
        rough = Pigment(BLUE.rgb, granulation=1)
        smooth = Pigment(BLUE.rgb, granulation=0)
        page = sheet(roughness=1)
        for ink in (rough, smooth):
            page.wash(ink, load=0.3, water=0.42)
        page.dry()
        coarse, fine = (page.amount(ink)[8:-8, 8:-8] for ink in (rough, smooth))
        self.assertGreater(coarse.std(), fine.std() + 0.015)
        self.assertLess(np.corrcoef(coarse.ravel(), page.tooth[8:-8, 8:-8].ravel())[0, 1], -0.35)

    def test_staining_colour_resists_rewetting(self):
        page = sheet()
        page.wash(YELLOW, PATCH)
        page.wash(BLUE, PATCH)
        page.dry()
        fixed = page.amount(YELLOW)
        original = page.amount(BLUE)
        page.wet(1)
        page.dry()
        np.testing.assert_array_equal(page.amount(YELLOW), fixed)
        self.assertGreater(np.abs(page.amount(BLUE) - original).sum(), 1)

    def test_glazing_is_subtractive_and_preserves_unpainted_paper(self):
        page = sheet()
        blank = page.image()
        page.wash(YELLOW, PATCH, load=0.4)
        page.dry()
        first = page.image()
        page.wash(BLUE, PATCH, load=0.5)
        page.dry()
        final = page.image()
        np.testing.assert_array_equal(blank[:8], final[:8])
        self.assertLess(first[36, 48, 2], blank[36, 48, 2])
        self.assertLess(final[36, 48, 0], first[36, 48, 0])
        self.assertLess(final[36, 48].mean(), first[36, 48].mean())


class StudioTests(unittest.TestCase):
    def test_journal_replays_the_drying_clock_brushes_and_lifting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "painting.jsonl"
            page = Watercolour(96, 72, seed=841, journal=path)
            page.wet(.46)
            page.wash(YELLOW, PATCH, water=.17)
            page.stroke(жест([(12, 18), (54, 27), (76, 35)], 14, сид=3),
                        BLUE, round_brush(), seed=21)
            page.step(3)
            page.drop(25, 20, 11, pigment=(40, 99, 108))
            page.lift([(23, 18, .9), (54, 26, .6)], round_brush())
            page.dry()
            page.stroke([(8, 31), (60, 62)], None, round_brush())
            with self.assertRaises(FileExistsError):
                Watercolour(96, 72, journal=path)
            proof = Watercolour.replay(path)
            np.testing.assert_array_equal(page.image(), proof.image())
            np.testing.assert_array_equal(page.water, proof.water)
            np.testing.assert_array_equal(page.amount(BLUE), proof.amount(BLUE))
            with path.open("a", encoding="utf-8") as stream:
                stream.write('{"operation":"png","arguments":{}}\n')
            with self.assertRaisesRegex(ValueError, "line 10"):
                Watercolour.replay(path)

    def test_brush_pressure_and_water_only_strokes(self):
        page = sheet()
        brush = round_brush(20)
        path = жест([(10, 36), (84, 36)], 20, сид=7)
        stroke = нажим_вдоль(path, [(0, 0.25), (0.3, 0.25), (0.7, 0.95), (1, 0.95)])
        page.stroke(stroke, None, brush)
        self.assertGreater(page.water[:, 66].sum(), page.water[:, 24].sum())
        np.testing.assert_array_equal(page.image(), sheet().image())
        page.stroke(stroke, BLUE, brush)
        self.assertGreater(page.amount(BLUE)[:, 66].sum(), page.amount(BLUE)[:, 24].sum())

    def test_blotted_colour_leaves_the_sheet(self):
        page = sheet()
        page.wash(BLUE)
        old = page.amount(BLUE).sum()
        taken = page.lift([(12, 36, 1), (82, 36, 1)], round_brush())
        self.assertGreater(taken, 5)
        self.assertAlmostEqual(old - page.amount(BLUE).sum(), taken, delta=.001)
        self.assertLess(page.water[36, 45], page.water[10, 45])

    def test_wet_checkpoint_and_subsequent_brush_randomness_are_reproducible(self):
        page = sheet()
        page.wet(0.5)
        page.stroke(тычок(21, 30), BLUE, round_brush())
        page.step(4)
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "wet.npz"
            page.save(file)
            other = Watercolour.load(file)
            for p in (page, other):
                p.stroke([(8, 40), (82, 30)], YELLOW, Кисть(ширина=10))
                p.dry()
            np.testing.assert_array_equal(page.image(), other.image())
            self.assertFalse(np.array_equal(page.image(), sheet().image()))
            path = Path(tmp) / "proof.png"
            page.png(path)
            self.assertEqual(path.read_bytes()[24:26], bytes((16, 2)))
            with Image.open(path) as png:
                self.assertEqual(png.size, (96, 72))
                np.testing.assert_allclose(np.asarray(png), page.image(), atol=1)

    def test_off_paper_and_zero_pressure_are_empty(self):
        page = sheet()
        page.stroke([(-60, 22), (-40, 10)], BLUE, round_brush())
        page.stroke([(1, 18, 0), (80, 18, 0)], BLUE, round_brush())
        self.assertEqual(page.amount(BLUE).sum(), 0)
        self.assertFalse(page.water.any())

    def test_reject_invalid_material_and_path_before_painting(self):
        page = sheet()
        for call in [lambda: Pigment((-1, 0, 0)), lambda: Pigment((5, 2, 1), staining=1.2),
                     lambda: page.wet(np.nan), lambda: page.wash(BLUE, (-1, 0, 7, 2)),
                     lambda: page.stroke([(2, 3), (9, np.inf)], BLUE, round_brush()),
                     lambda: page.stroke([(3, 4)], BLUE, round_brush(), load=-1),
                     lambda: page.step(-1)]:
            with self.assertRaises(ValueError):
                call()
        self.assertFalse(page.water.any())

    def test_oil_canvas_continues_to_paint(self):
        oil = Холст(96, 72, ядра=1, подсказки=False, замер=False)
        before = oil.картинка().copy()
        oil.мазок(жест([(5, 36), (91, 36)], 12, сид=15), BLUE.rgb, round_brush(), сид=11)
        self.assertFalse(np.array_equal(oil.картинка(), before))
