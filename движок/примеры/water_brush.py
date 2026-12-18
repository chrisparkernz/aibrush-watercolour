"""Pull blue into a second wash. Compare the same gesture with paint and water."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from кисть import Кисть, Pigment, Watercolour


def comparison():
    page = Watercolour(1080, 238, roughness=.65, seed=314)
    blue = Pigment((29, 70, 132), granulation=.31, staining=.16)
    ochre = Pigment((190, 79, 28), granulation=.22, staining=.30)
    flat = Кисть(ширина=51, клочки=.34)
    mop = Кисть(форма="круглая", ширина=84)

    for x in (180, 540, 900):
        page.stroke([(x-141, 105, .31), (x-66, 78, .8), (x-42, 83, .69),
                     (x+16, 64, 1), (x+62, 80, .75), (x+145, 108, .22)],
                    blue, flat, water=.78, load=.72, seed=23)
        page.stroke([(x-148, 164, .31), (x-63, 137, .82), (x+18, 133, .83),
                     (x+138, 165, .37)], ochre, flat, water=.51, load=.49, seed=51)
    page.step(3)

    for x, tool in [(180, "paint"), (540, "wet"), (900, "pull")]:
        path = [(x-12, 72, .9), (x-9, 102, 1), (x+16, 137, .85), (x+29, 188, .18)]
        if tool == "paint":
            page.stroke(path, blue, mop, water=.8, load=.37, seed=82)
        else:
            page.water_brush(path, mop, water=.8, force=0 if tool == "wet" else 1, seed=82)
    page.dry()
    return page


if __name__ == "__main__":
    comparison().png(sys.argv[1] if len(sys.argv) > 1 else "water-brush.png")
