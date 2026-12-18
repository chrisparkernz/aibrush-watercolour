# Painting with watercolour

The sheet keeps track of liquid on the surface, moisture in the fibres, colour travelling in the liquid and colour deposited on paper. Only painting actions and explicit drying steps change the sheet. Time spent looking at a preview has no effect.

## Try the sample

From the repository root in PowerShell, run the following command to paint the eight examples shown in the README. Choose a new output name to keep an earlier export.

```powershell
uv run --python 3.14 --with-requirements requirements.txt python движок/примеры/watercolour.py swatches.png
```

The fork uses AIbrush's existing dependencies. The watercolour engine runs locally and makes no network requests. It has no telemetry or usage reporting.

## Paint a wash

Save the following example as `wash.py` in the repository root. It paints into damp paper, drops in clean water, saves a wet checkpoint and adds a glaze once the sheet has dried. Use a fresh folder for outputs you want to keep. Running the script again replaces the checkpoint and PNG.

```python
from кисть import Кисть, Pigment, Watercolour

page = Watercolour(640, 320, seed=42)
blue = Pigment((28, 66, 128), granulation=.45, staining=.25)
brush = Кисть(форма="круглая", ширина=90)
page.wet(.66)
page.stroke([(60, 170, .3), (305, 140, 1), (565, 190, .55)], blue, brush)
page.step(10)
page.drop(255, 144, 25)
page.save("damp.npz")
page.dry()
page.stroke([(232, 65), (350, 269)], (220, 104, 29), brush, load=.55)
page.dry()
page.png("glaze.png")
```

Run the script from the repository root in PowerShell. The first command lets Python find the engine. The second runs the example with the project's dependencies.

```powershell
$env:PYTHONPATH = (Resolve-Path 'движок').Path
uv run --python 3.14 --with-requirements requirements.txt python wash.py
```

Open `glaze.png` to see the warm stroke across the dry blue. To try a softer crossing, replace the first `page.dry()` with `page.step(2)` and give the second export a different name. To return to the instant after the drop, load `damp.npz` with `page = Watercolour.load("damp.npz")`.

A sheet takes width and height in pixels. The optional `paper` colour is an sRGB triple of integers from 0 to 255. The `roughness` setting ranges from 0 for smooth paper to 1 for a strong surface texture. Using the same seed reproduces both the paper and the sequence of brush contacts.

## Choose the edge before painting

There are three separate decisions. The water already on the paper determines where colour can travel. Water on the brush controls how readily a new mark flows. Pigment load controls the amount of colour. For a paler wash with the same wet edge, reduce the load and keep both water settings.

These figures come from one blue stroke on three sheets with the same paper grain. The last column measures how much pigment finished outside the pixels the brush initially touched, as a percentage of the whole stroke.

| Paper before contact | Brush water | Pigment load | Typical use | Colour beyond the stroke |
| --- | --- | --- | --- | --- |
| Dry | 0.28 | 0.57 | A defined silhouette | Under 0.01% |
| Damp, `page.wet(.37)` | 0.28 | 0.57 | An edge with a little give | About 3% |
| Wet, `page.wet(.74)` | 0.28 | 0.57 | Distant mist or a soft cloud | About 12% |

To repeat the comparison, save this second example as `edges.py` and use its name in the same PowerShell command. It prints the percentage and saves three small PNGs. The fixed brush seed keeps the bristle contact identical. Changing the brush width, pressure, pigment or amount of water changes the figures.

```python
from кисть import Кисть, Pigment, Watercolour

blue = Pigment((39, 88, 145), granulation=.22, staining=.19)
brush = Кисть(форма="круглая", ширина=24, шаг=2.08, клочки=.54,
              запас=64, отставание=.16, сухость=.04)
path = [(24, 48, 1), (136, 48, 1)]
for name, water in [("dry", 0), ("damp", .37), ("wet", .74)]:
    page = Watercolour(160, 96, seed=42, roughness=.46)
    page.wet(water)
    page.stroke(path, blue, brush, load=.57, water=.28, seed=2)
    initial = page.amount(blue)
    page.dry()
    outside = page.amount(blue)[initial == 0].sum()
    print(name, round(float(100 * outside / initial.sum()), 3), "%")
    page.png(name + ".png")
```

## Move colour with clean water

A clean brush can pull one wet wash into another. Start inside the first colour and draw the path across the gap. In the [brush comparison](движок/примеры/water_brush.py), the first brush carries fresh blue, the second adds water, and the last drags blue into ochre.

![The last brush pulls blue across the gap and leaves a darker ochre edge](water-brush.png)

To try this on the damp checkpoint from the first exercise, save the following script as `pull.py` and run it in the same folder as `damp.npz`. It leaves the checkpoint untouched.

```python
from кисть import Кисть, Watercolour

page = Watercolour.load("damp.npz")
brush = Кисть(форма="круглая", ширина=76)
path = [(328, 145, .9), (358, 190, 1), (332, 250, .6)]
page.water_brush(path, brush, water=.8, force=.9, seed=2)
page.dry()
page.png("pull.png")
```

The moving brush follows the bends in your path. Both controls run from 0 to 1. The default water supply is 0.8 and the default force is 0.84.

| To do this | Use this gesture |
| --- | --- |
| Soften the edge without dragging it | Set `force=0`. Water will still spread during drying. |
| Bring two washes together | Use `force=.9` and brush from the first wash into the second while both are wet. |
| Move wet colour without adding water | Set `water=0`. The brush can only move loose colour where the water already connects the strokes. |
| Take colour off the sheet | Use `page.lift(path, brush)`. A moving water brush keeps the pigment on the sheet. |

The brush wets the path and pushes colour during the call. Advancing time with `page.step(5)` lets that colour spread and settle. A single dab just wets the spot. If a previous wash has dried, water can loosen some of it. A pigment with staining set to 1 stays fixed once dry.

The original `page.stroke(path, None, brush)` still lays down clean water under the bristles. The water brush wets a little beyond the bristles as well. Journals record brush direction, water and force so the stroke survives replay.

## Paint a landscape in layers

These are starting points from a 1,800 × 1,080 landscape on warm paper with `roughness=.46`. The widths are pixels at that size.

1. **Reserve the light.** Leave bare paper for snow, the sun and the brightest glints. A white pigment transmits light through the colour already there. It cannot cover a dark wash. Allow a little space around the brightest shapes if the neighbouring paint is wet.
2. **Float the sky.** Pre-wet the sheet with `page.wet(.72)`. Build the broad colour from pale washes. For a soft cloud, try a round brush 85 pixels wide with `load=.57, water=.28`. Cross it with a narrower rose stroke at `load=.49, water=.36` before drying. Blot the underside with `page.lift(path, brush, strength=.6)` while colour still moves.
3. **Break up the mountain.** Dry the sheet. Glaze the shaded side in blue. Keep the light face open. Pull short diagonal marks down the rock with a split flat brush such as `Кисть(форма="плоская", ширина=9, клочки=.95, просветы=.29, сухость=.49)`. At brush water 0 the grain interrupts the marks. Try 0.085 for broken streaks or 0.21 for more continuous strokes. Use a dry sheet for each comparison.
4. **Set the trees at different distances.** Paint distant trees into damp paper and lift a thin strip of mist along their bases. Let that dry. For the nearer trees, taper a round brush from the trunk towards each branch tip. Use little water, around 0.01 to 0.04, so that many crossing strokes keep their shape.
5. **Reflect the shore.** Start the water brush in a wet patch of colour just below the bank. Pull it down the page with `water=.7, force=.65`. A short sideways pass through the wet reflection can suggest a ripple. Leave a few narrow gaps under the light source. Save a checkpoint before adding the darkest bank.

### If the wash goes wrong

| What you see | What to change |
| --- | --- |
| A straight line through the mist | A pre-wetted rectangle ended inside the wash. Extend it past the painted region or taper the wet edge with a clean brush carrying `None` as its colour. |
| A dark centre where branches meet | Repeated passes add pigment. Reduce the load on each pass. More water can carry the colour farther without making it lighter overall. |
| Little colour comes off the sheet | Lift earlier or rewet the mark with `page.stroke(path, None, brush, water=.75)`, then lift. Highly staining colour resists removal. A completely dry mark yields nothing. |
| A glaze disturbs the first layer | Dry fully between passes, use less water on the next brush or increase the first pigment's staining before painting. |
| A large export looks sharper than the study | Water spreads in pixels. Check a crop at the intended resolution and adjust wetness and brush width before starting the whole sheet. |

For a wide band of mist, you can also wet the paper one row at a time. On a sheet 640 pixels wide, vary `y` from 0 to 99 and call `page.wet(.51 * y / 100, (0, y, 640, y + 1))` for each row. Continue at 0.51 below row 99. This gives the upper edge a gradual transition. Allow for the fact that repeated wetting adds water each time.

In a separate test, a wash of the blue above at `load=.45, water=.8` was lifted with the same path, brush and brush seed at strength 0.85. After 10 steps the lift removed about 81% as much colour as an immediate lift. After 20 steps it removed about 18%, and after 40 it removed none. A deeper pool stays wet longer. Use `page.dry()` whenever the sheet must be completely dry.

## Colour and water

- Pass a pigment or an sRGB triple to `stroke`. Use an existing AIbrush brush and path, including pressure profiles, gestures and dabs. A list of coordinate pairs uses the engine's automatic pressure. A third coordinate sets pressure from 0 to 1.
- The brush carries independent amounts of water and pigment, both from 0 to 1. Raise `water` to increase flow. Lower `load` to make a paler wash. With zero water on dry paper the brush skips hollows in the grain.
- Set `granulation` near 1 for heavier deposits in the hollows, or near 0 for a smoother glaze. Set `staining` near 1 for pigment that stays put after settling. These are artist controls, not measured properties of any brand.
- Use `page.wash(blue, (20, 40, 240, 160), water=.8, load=.4)` for an even rectangle. The box gives the left and top edges and the exclusive right and bottom edges. Omitting it covers the sheet.
- Pre-wet a region with `page.wet(.7, box)`. For an irregular wet edge, use `page.stroke(path, None, brush)`. A drop of clean water creates a backrun in damp paint. The same call accepts an optional pigment. A thirsty brush lifts colour and water with `page.lift(path, brush, strength=.8)` and returns the mass of pigment removed.
- Advance the water with `page.step(5)`. Finish evaporation with `page.dry()` before a crisp second wash. Pigments with low staining can still move when rewetted.

### Save, inspect and replay

- The preview from `page.image()` is a new 8-bit RGB array. The file written by `page.png(path)` is a 16-bit sRGB PNG. Neither operation dries the painting.
- Resume a snapshot with `page = Watercolour.load("damp.npz")`. A snapshot includes both water fields, individual pigment deposits, suspended pigment, the paper settings and the next brush seed.
- Give a new sheet a fresh path such as `journal="wash.jsonl"` to record editable brush paths, pigment settings, water, lifting and drying in order. Existing journals are protected from replacement. To repaint a journal, use `page = Watercolour.replay("wash.jsonl")`. Replaying and opening snapshots leave the source files untouched. Watercolour and oil journals use different formats.
- For measurement, `page.amount(blue)` returns an independent array of total pigment mass per pixel. A plain RGB triple selects the default pigment with granulation 0.2 and staining 0.5. For custom properties, pass the same pigment you painted with. Treat the surface water, paper moisture and grain arrays (`water`, `moisture` and `tooth`) as read-only.

## Model and limits

AIbrush generates the pressure path, bristle positions and subpixel coverage. The watercolour solver transfers water and suspended pigment across neighbouring cells in matched quantities. Pressure differences drive flow, damp fibres ease the advance, and evaporation and deposition concentrate colour near the receding edge. The paper relief influences both water uptake and where heavy particles settle. Overlapping transparent layers add optical depth in the oil engine's twelve wavelength bands.

The distinction between surface water, capillary moisture and pigment deposition follows the ideas in [Curtis et al., Computer-Generated Watercolor](https://grail.cs.washington.edu/wp-content/uploads/2015/08/curtis-1997-cgw.pdf). This implementation uses local exchanges and a transparent optical model. It does not simulate a tilted sheet, buckling, or measured pigment spectra. Time is in simulation steps, and the spread of a stroke is measured in pixels.

Use a limited palette for large prints. Every distinct combination of colour, granulation and staining needs two 32-bit fields for the whole page. A 4,800 × 2,400 sheet needs about 88 MiB per pigment, plus the paper and temporary flow calculations. Vary the load of an existing pigment for lighter tones.

## Checks

Run these commands in PowerShell from the repository root to test the solver, brush handling, wet checkpoints, editable journals, PNG export and oil compatibility. The suite runs the Python examples above in a temporary folder, resumes the wet checkpoint and checks edge spread across three paper seeds.

```powershell
$env:PYTHONPATH = (Resolve-Path 'движок').Path
uv run --python 3.14 --with-requirements requirements.txt python -m unittest discover -s tests -v
```
