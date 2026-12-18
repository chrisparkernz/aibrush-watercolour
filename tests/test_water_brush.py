"""A clean brush moves existing colour along a wet stroke."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from кисть import Кисть, Pigment, Watercolour

BLUE = Pigment((36, 77, 137), .34, .14)
EARTH = Pigment((176, 69, 33), .22, .38)
BRUSH = Кисть(форма="круглая", ширина=34)
PATH = [(32, 47, 1), (61, 47, .97), (103, 47, .7)]


def washes(**options):
    page = Watercolour(128, 96, seed=141, **options)
    page.wash(BLUE, (21, 29, 51, 68), load=.7, water=.64)
    page.wash(EARTH, (57, 29, 94, 68), load=.54, water=.58)
    return page


def total(page, pigment):
    return page.amount(pigment).sum(dtype=float)


class WaterBrushTests(unittest.TestCase):
    def test_push_brings_two_washes_together_without_adding_paint(self):
        page, still = washes(), washes()
        before = [total(page, c) for c in (BLUE, EARTH)]
        still.water_brush(PATH, BRUSH, force=0)
        page.water_brush(PATH, BRUSH, force=1)
        np.testing.assert_array_equal(page.water, still.water)
        for sheet in (page, still):
            sheet.dry()
        def overlap(sheet):
            return np.minimum(sheet.amount(BLUE), sheet.amount(EARTH)).sum()
        self.assertGreater(overlap(page), overlap(still) + 1)
        self.assertGreater(page.amount(BLUE)[:, 57:].sum(), 5)
        np.testing.assert_allclose([total(page, c) for c in (BLUE, EARTH)], before, rtol=1e-6)

    def test_direction_follows_the_turn_even_if_the_path_ends_where_it_started(self):
        page = Watercolour(128, 112)
        page.drop(86, 48, 9, pigment=BLUE)
        page.water_brush([(30, 24, 1), (81, 25, 1), (86, 48, 1), (82, 84, 1),
                          (26, 78, 1), (30, 24, 1)], BRUSH, force=1)
        self.assertGreater(page.amount(BLUE)[58:].sum(), 4)

    def test_full_force_near_edges_keeps_each_colour_and_does_not_wrap(self):
        page = washes()
        before = [total(page, c) for c in (BLUE, EARTH)]
        for _ in range(3):
            page.water_brush([(88, 52, 1), (41, 43, 1), (-15, 25, 1)], BRUSH, force=1)
        for pigment, mass in zip((BLUE, EARTH), before):
            paint = page.amount(pigment)
            self.assertGreaterEqual(paint.min(), 0)
            self.assertFalse(paint[:, -1].any())
            np.testing.assert_allclose(total(page, pigment), mass, rtol=1e-6)

    def test_dry_staining_paint_stays_fixed_while_loose_colour_moves(self):
        page = Watercolour(128, 96)
        stain = Pigment(BLUE.rgb, staining=1)
        for c in (BLUE, stain):
            page.wash(c, (22, 33, 47, 64), water=0)
        original = page.amount(stain)
        page.water_brush(PATH, BRUSH)
        page.dry()
        np.testing.assert_array_equal(original, page.amount(stain))
        self.assertGreater(page.amount(BLUE)[:, 49:].sum(), 1)

    def test_dab_wets_a_blank_sheet_and_pressureless_strokes_leave_it_alone(self):
        page = Watercolour(128, 96)
        blank = page.image()
        page.water_brush([(35, 32)], BRUSH)
        self.assertTrue(page.water.any())
        np.testing.assert_array_equal(page.image(), blank)
        water = page.water.copy()
        page.water_brush([(25, 25, 0), (91, 51, 0)], BRUSH)
        page.water_brush([(-96, -94), (-75, -88)], BRUSH)
        np.testing.assert_array_equal(page.water, water)

    def test_invalid_settings_fail_before_the_sheet_changes(self):
        page = washes()
        before = page.water.copy()
        for settings in (dict(water=-.1), dict(force=1.1), dict(force=np.nan)):
            with self.assertRaises(ValueError):
                page.water_brush(PATH, BRUSH, **settings)
        np.testing.assert_array_equal(page.water, before)

    def test_wet_replay_and_snapshot_preserve_motion_and_the_next_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "brush.jsonl"
            wet = Path(folder) / "wet.npz"
            page = washes(journal=log)
            page.water_brush(PATH, BRUSH, water=.79, force=.63, seed=30)
            page.step(3)
            page.save(wet)
            replay = Watercolour.replay(log)
            restored = Watercolour.load(wet)
            for sheet in (page, replay, restored):
                sheet.water_brush(PATH[::-1], BRUSH)
                sheet.dry()
            for sheet in (replay, restored):
                np.testing.assert_array_equal(page.image(), sheet.image())
                for pigment in (BLUE, EARTH):
                    np.testing.assert_array_equal(page.amount(pigment), sheet.amount(pigment))
