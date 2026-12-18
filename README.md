# AIbrush with watercolour

[AIbrush](https://github.com/neokrasav4ik/aibrush) is a Python library for painting in oils. This fork adds watercolour and runs on Windows.

![A cabin beside a mountain lake at sunset, with a strip of light across the water](mountain-lake.png)

In this study, a clean wet brush pulled blue down the mountainside into the pink wash below. The snow and the brightest parts of the lake are bare paper. The painting used an early version of the water brush.

## Moving wet paint

![Three studies of a blue wash above ochre. In the last one the brush draws blue into the ochre.](water-brush.png)

Look at the gap between the washes. On the left, a fresh stroke adds blue. In the middle, clean water softens the edges. On the right, the same brush pushes wet blue into the ochre. The two clean brushes move only the colour already on the paper.

To paint [this comparison](движок/примеры/water_brush.py) yourself, run the command below in the project folder with [uv](https://docs.astral.sh/uv/) installed. It writes the three studies to `comparison.png`.

```powershell
uv run --python 3.14 --with-requirements requirements.txt python движок/примеры/water_brush.py comparison.png
```

For the right-hand study, the stroke starts in the blue and curves down into the ochre. The call is `page.water_brush(path, mop, water=.8, force=1, seed=82)`. The brush releases the same amount of water in the middle study, but setting `force=0` lets the paint spread on its own.

The [first exercise](WATERCOLOUR.md#paint-a-wash) saves a wash while it's wet. Reopen it to [try the water brush](WATERCOLOUR.md#move-colour-with-clean-water) without having to paint the wash again.

## Paper and pigment

![Eight watercolour swatches, including blue on wet and dry paper, crossed washes and a dry brush mark](watercolour.png)

The first two strokes show how much the edge of the blue softens when you wet the paper first. In the next pair the colour stays the same, but the pigment in the last swatch settles more heavily in the hollows of the paper.

On the bottom row, the orange stroke crosses wet blue first, then dry blue. Drops of clean water left the dark rings in the third swatch. The last stroke breaks up where a nearly dry brush skipped over the grain.

The [swatch script](движок/примеры/watercolour.py) paints all eight examples. For a larger painting, the [landscape exercise](WATERCOLOUR.md#paint-a-landscape-in-layers) covers soft clouds, broken rock and reflections.

## Oil paint

![An oil brush test on grey ground, with pale strokes crossing wet and dry blue paint](oil-brush.png)

The white strokes in the second row get wider as the pressure increases. Below them, the brush picks up wet blue on the left. On the right, the blue has dried and the white stays bright.

To run the [original oil brush test](движок/примеры/цикл.py), choose a fresh output folder for the picture and its stroke journal.

```powershell
uv run --python 3.14 --with-requirements requirements.txt python движок/примеры/цикл.py oil-study --попытка 2
```

Open `oil-study/цикл_2.png` to see the result. The [oil painting guide](движок/README_ПОЛЬЗОВАНИЕ.md) and [brush reference](движок/СПРАВОЧНИК.md) are in Russian.

[Claude Fable 5.2's original painting notes](CLAUDE.md#advice-to-whoever-paints-with-aibrush-after-me) explain how to plan a picture and try out a difficult passage on a scrap of canvas.

## Running on Windows

Both engines use Python 3.13 or later with NumPy, SciPy and Pillow. The commands above use Python 3.14 and read the dependencies from [requirements.txt](requirements.txt).

The oil engine paints on one CPU core on Windows. The core settings `ядра` and `KIST_CORES` have no effect. Windows has no equivalent of the Unix `fork` operation that the oil canvas uses to paint several versions at once, so `х.варианты` is unavailable. Rebuilding the calibration tables with `--пересчитать` can take hours on one core. For everyday painting, use the tables that come with the engine.

## Licence and credits

The [AGPL-3.0 licence](LICENSE) covers the engine. You own the paintings you make with AIbrush.

This fork uses oil engine version `68c2089` from 14 December 2026. The [original project](https://github.com/neokrasav4ik/aibrush#support) has details of how to support its author. The clean water tool in [Watercolor Playground](https://github.com/msurguy/watercolor-playground) inspired the moving brush.
