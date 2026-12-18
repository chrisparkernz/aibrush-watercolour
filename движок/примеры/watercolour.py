"""A small sheet of eight watercolour techniques. No reference images needed."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from кисть import Watercolour, Pigment, Кисть, жест, нажим_вдоль


def swatches():
    sheet = Watercolour(1080, 420, paper=(254, 252, 247), seed=42)
    lake = Pigment((11, 66, 137), .04, .18)
    earth = Pigment((208, 73, 19), .28, .3)
    cobalt = Pigment(lake.rgb, 1, .18)
    round_brush = Кисть(форма="круглая", ширина=43)
    flat = Кисть(ширина=82, клочки=.3)

    def band(x, y, colour, water=.63, load=.71):
        sheet.stroke([(x-91, y+8, .97), (x-9, y-7, .92), (x+94, y+1, .97)],
                     colour, flat, water=water, load=load, seed=78)

    # One paint and one gesture on dry and pre-wetted paper.
    sheet.wet(.94, (293, 22, 517, 190))
    for x in [135, 405]:
        band(x, 102, lake, water=.48)
    # Identical washes with different granulation.
    band(675, 102, lake)
    band(945, 102, cobalt)
    # Start the two crosses and a patch that will receive a backrun.
    sheet.wet(.74, (18, 222, 252, 406))
    band(135, 316, lake)
    band(405, 316, lake)
    band(675, 316, lake)
    sheet.step(5)
    sheet.stroke([(121, 243, .75), (149, 393, .95)], earth, round_brush, load=.95)
    sheet.step(2)
    for x, y, radius in [(645, 312, 20), (676, 302, 21), (708, 314, 17), (672, 326, 16)]:
        sheet.drop(x, y, radius)
    sheet.dry()
    # Glaze over dry colour. Use a thirsty brush on textured paper.
    sheet.stroke([(391, 243, .75), (419, 393, .95)], earth, round_brush, load=.95)
    path = жест([(840, 365), (885, 279), (963, 334), (1051, 254)], 45, сид=13)
    stroke = нажим_вдоль(path, [(0, .06), (.25, 1), (.68, .78), (1, .12)])
    sheet.stroke(stroke, lake, round_brush, water=0, load=1)
    sheet.dry()
    return sheet


if __name__ == "__main__":
    swatches().png(sys.argv[1] if len(sys.argv) > 1 else "watercolour.png")
