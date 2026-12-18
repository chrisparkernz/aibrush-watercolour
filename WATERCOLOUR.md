# Painting with watercolour

The sheet keeps track of liquid on the surface, moisture in the fibres, colour travelling in the liquid and colour deposited on paper. Only painting actions and explicit drying steps change the sheet. Time spent looking at a preview has no effect.

## Try the sample

From the repository root in PowerShell, run the following command to paint the eight examples shown in the README. Choose a new output name to keep an earlier export.

```powershell
uv run --python 3.14 --with-requirements requirements.txt python движок/примеры/watercolour.py swatches.png
```

The fork uses AIbrush's existing dependencies. The watercolour engine runs locally and makes no network requests. It has no telemetry or usage reporting.

## Paint a wash

Set `$env:PYTHONPATH = (Resolve-Path 'движок').Path` in PowerShell so that Python can import the engine. The following script paints into damp paper, drops in clean water, saves the wet painting and adds a crisp glaze once the sheet has dried.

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

A sheet takes width and height in pixels. The optional `paper` colour is an sRGB triple of integers from 0 to 255. The `roughness` setting ranges from 0 for smooth paper to 1 for a strong surface texture. Using the same seed reproduces both the paper and the sequence of brush contacts.

### Colour and water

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
- For measurement, `page.amount(blue)` gives total pigment mass per pixel. Treat the surface water, paper moisture and grain arrays (`water`, `moisture` and `tooth`) as read-only.

## Model and limits

AIbrush generates the pressure path, bristle positions and subpixel coverage. The watercolour solver transfers water and suspended pigment across neighbouring cells in matched quantities. Pressure differences drive flow, damp fibres ease the advance, and evaporation and deposition concentrate colour near the receding edge. The paper relief influences both water uptake and where heavy particles settle. Overlapping transparent layers add optical depth in the oil engine's twelve wavelength bands.

The distinction between surface water, capillary moisture and pigment deposition follows the ideas in [Curtis et al., Computer-Generated Watercolor](https://grail.cs.washington.edu/wp-content/uploads/2015/08/curtis-1997-cgw.pdf). This implementation uses local exchanges and a transparent optical model. It does not simulate a tilted sheet, buckling, or measured pigment spectra. Time is in simulation steps, and the spread of a stroke is measured in pixels.

Use a limited palette for large prints. Every distinct combination of colour, granulation and staining needs two 32-bit fields for the whole page. A 4,800 × 2,400 sheet needs about 88 MiB per pigment, plus the paper and temporary flow calculations. Vary the load of an existing pigment for lighter tones.

## Checks

Run these commands in PowerShell from the repository root to test the solver, brush handling, wet checkpoints, editable journals, PNG export and oil compatibility.

```powershell
$env:PYTHONPATH = (Resolve-Path 'движок').Path
uv run --python 3.14 --with-requirements requirements.txt python -m unittest discover -s tests -v
```
