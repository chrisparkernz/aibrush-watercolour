"""Watercolour on absorbent paper. The caller advances the drying clock."""
from dataclasses import asdict, dataclass
import json

import numpy as np

from .water_brush import impression, push_colour, water_contact
from .water_flow import paper_tooth, tick
from .water_journal import new_journal, recorded, replay
from .краска import ОБРАТНО, ПОЛОС, в_линейный, из_линейного, отражение
from .хранилище import _писать_png, в_16


def _unit(value, name):
    if not np.isscalar(value) or not 0 <= float(value) <= 1:
        raise ValueError(f"{name} must be between 0 and 1")
    return float(value)


def _rgb(value):
    colour = np.asarray(value)
    if colour.shape != (3,) or colour.dtype.kind not in "iu" or (colour < 0).any() or (colour > 255).any():
        raise ValueError("Colour must be three sRGB integers between 0 and 255")
    return tuple(map(int, colour))


def _integer(value, minimum=0):
    if not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"Expected an integer of at least {minimum}")
    return int(value)


@dataclass(frozen=True)
class Pigment:
    """Full-strength sRGB, tendency to collect in hollows, resistance to lifting."""
    rgb: tuple[int, int, int]
    granulation: float = .2
    staining: float = .5

    def __post_init__(self):
        object.__setattr__(self, "rgb", _rgb(self.rgb))
        for key in ("granulation", "staining"):
            object.__setattr__(self, key, _unit(getattr(self, key), key))


class Watercolour:
    """A sheet with free water, absorbed moisture and independent pigment masses."""

    def __init__(self, width, height, *, paper=(253, 251, 245), roughness=.65, seed=0, journal=None):
        self.width = _integer(width, 1)
        self.height = _integer(height, 1)
        self.paper = _rgb(paper)
        self.roughness = _unit(roughness, "roughness")
        self.seed = _integer(seed)
        self.water = np.zeros((height, width), np.float32)
        self.moisture = np.zeros_like(self.water)
        self.tooth = paper_tooth(self.water.shape, self.seed, self.roughness)
        self._paints = {}
        self._stroke = 0
        self._journal = new_journal(journal, width=self.width, height=self.height,
                                    paper=self.paper, roughness=self.roughness, seed=self.seed)

    @classmethod
    def replay(cls, path):
        """Repaint a journal in order without changing the original file."""
        return replay(path, cls, Pigment)

    def _box(self, box):
        if box is None:
            return np.s_[:, :]
        x, y, right, bottom = map(_integer, box)
        if not (x < right <= self.width and y < bottom <= self.height):
            raise ValueError("Box must be a non-empty rectangle inside the paper")
        return np.s_[y:bottom, x:right]

    def amount(self, pigment):
        """Total mass per pixel. An RGB triple selects the default pigment."""
        if not isinstance(pigment, Pigment):
            pigment = Pigment(pigment)
        if pigment not in self._paints:
            return np.zeros_like(self.water)
        moving, fixed = self._paints[pigment]
        return moving + fixed

    def _apply(self, box, mask, colour, water, load):
        if colour is not None and not isinstance(colour, Pigment):
            colour = Pigment(colour)
        film = self.water[box]
        incoming = water * mask
        # Fresh water loosens a fraction of previously settled paint.
        if water:
            for ink, (moving, fixed) in self._paints.items():
                if ink.staining == 1:
                    continue
                release = fixed[box] * (.72 * (1-ink.staining) * incoming)
                fixed[box] -= release
                moving[box] += release
        film += incoming
        if colour is not None and load:
            if colour not in self._paints:
                self._paints[colour] = np.zeros_like(self.water), np.zeros_like(self.water)
            moving, fixed = self._paints[colour]
            mass = load * mask
            moving[box] += np.where(film > 0, mass, 0)
            fixed[box] += np.where(film > 0, 0, mass)

    @recorded
    def wet(self, water=1., box=None):
        """Pre-wet an area or drop clean water into a drying wash."""
        self._apply(self._box(box), 1., None, _unit(water, "water"), 0)

    @recorded
    def drop(self, x, y, radius, *, water=1., pigment=None, load=.5):
        """Place a domed bead of clean water or colour, clipped at the page edge."""
        if not np.isfinite([x, y, radius]).all() or radius <= 0:
            raise ValueError("A drop needs a finite centre and positive radius")
        water, load = _unit(water, "water"), _unit(load, "load")
        left, top = max(0, int(x-radius)), max(0, int(y-radius))
        right, bottom = min(self.width, int(x+radius)+1), min(self.height, int(y+radius)+1)
        if left >= right or top >= bottom:
            return
        box = np.s_[top:bottom, left:right]
        yy, xx = np.ogrid[box]
        radial = ((xx-x)**2 + (yy-y)**2) / radius**2
        depth = np.sqrt(np.maximum(0, 1 - radial)).astype(np.float32)
        self._apply(box, depth, pigment, water, load)

    @recorded
    def wash(self, pigment, box=None, *, load=.5, water=.8):
        """Even wash over (left, top, right, bottom) or the entire sheet."""
        self._apply(self._box(box), 1., pigment, _unit(water, "water"), _unit(load, "load"))

    def _imprint(self, points, brush, seed, *, motion=False):
        random = np.random.default_rng([self.seed, self._stroke] if seed is None else _integer(seed))
        return impression(points, brush, self.water.shape, random, motion=motion)

    @recorded
    def stroke(self, points, pigment, brush, *, load=.6, water=.7, seed=None):
        """Use an AIbrush path or control points. None carries clean water."""
        load, water = _unit(load, "load"), _unit(water, "water")
        if pigment is not None and not isinstance(pigment, Pigment):
            pigment = Pigment(pigment)
        hit = self._imprint(points, brush, seed)
        if hit is not None:
            box, mask = hit
            # A thirsty brush skims the peaks. A full brush wets the hollows too.
            dry = np.maximum(0, 1 - 4 * (water + self.water[box] + self.moisture[box]))
            mask *= np.clip(1 - dry * (.56 - self.tooth[box]), 0, 1)
            self._apply(box, mask, pigment, water, load)
        self._stroke += 1

    @recorded
    def water_brush(self, points, brush, *, water=.8, force=.84, seed=None):
        """Wet the path and push mobile colour along it. Zero force only wets."""
        water, force = _unit(water, "water"), _unit(force, "force")
        hit = self._imprint(points, brush, seed, motion=True)
        if hit is not None:
            box, mask, track = hit
            footprint, contact = water_contact(mask, brush.ширина)
            self._apply(box, footprint, None, water, 0)
            push_colour(self._paints, self.water, box, contact, track, brush.ширина, force)
        self._stroke += 1

    @recorded
    def lift(self, points, brush, *, strength=.85, seed=None):
        """Blot liquid and colour with a thirsty brush. Return the mass removed."""
        strength = _unit(strength, "strength")
        hit = self._imprint(points, brush, seed)
        removed = 0.
        if hit is not None:
            box, mask = hit
            pickup = strength * mask
            damp = np.minimum(1, self.water[box] + self.moisture[box])
            for ink, (moving, fixed) in self._paints.items():
                free = pickup * moving[box]
                stuck = pickup * damp * (1 - ink.staining) * fixed[box]
                moving[box] -= free
                fixed[box] -= stuck
                removed += (free + stuck).sum(dtype=float)
            self.water[box] *= 1 - pickup
            self.moisture[box] *= 1 - .25 * pickup
        self._stroke += 1
        return float(removed)

    @recorded
    def step(self, ticks=1):
        """Let water and pigment move without automatically drying the wash."""
        for _ in range(_integer(ticks)):
            if not tick(self.water, self.moisture, self.tooth, self._paints):
                break

    @recorded
    def dry(self):
        """Finish by evaporation, preserving the flows during drying."""
        while tick(self.water, self.moisture, self.tooth, self._paints):
            pass

    def _bands(self):
        # Transparent optical depths add in the engine's twelve wavelength
        # bands. Work in strips so a print does not require a full spectrum cube.
        white = отражение(np.ones(3))
        absorption = {ink: -np.log(отражение(в_линейный(ink.rgb)) / white)
                      for ink in self._paints}
        paper = в_линейный(self.paper)
        for start in range(0, self.height, 96):
            rows = slice(start, start + 96)
            grain = self.tooth[rows]
            density = np.zeros((*grain.shape, ПОЛОС), dtype=np.float32)
            for ink, (moving, fixed) in self._paints.items():
                mass = moving[rows] + fixed[rows]
                if mass.any():
                    density += mass[..., None] * absorption[ink].astype(np.float32)
            transmission = np.exp(-density) @ ОБРАТНО.T
            linear = np.clip(transmission, 0, 1) * paper * (1 + .043 * grain[..., None])
            yield из_линейного(linear)

    def image(self):
        """An independent 8-bit sRGB preview of the current state."""
        return np.concatenate([(band * 255 + .5).astype(np.uint8) for band in self._bands()])

    def png(self, path):
        """Export 16-bit sRGB without advancing the drying clock."""
        _писать_png(path, self.height, self.width, 3, (в_16(band) for band in self._bands()))

    def save(self, path):
        """Checkpoint a wet or dry sheet, including the seed of the next stroke."""
        meta = dict(version=1, paper=self.paper, roughness=self.roughness, seed=self.seed,
                    stroke=self._stroke, pigments=[asdict(ink) for ink in self._paints])
        states = {f"p{i}_{j}": field for i, pair in enumerate(self._paints.values())
                  for j, field in enumerate(pair)}
        with open(path, "wb") as out:
            np.savez_compressed(out, meta=json.dumps(meta), water=self.water,
                                moisture=self.moisture, **states)

    @classmethod
    def load(cls, path):
        """Resume a checkpoint. Arrays never contain Python objects."""
        with np.load(path, allow_pickle=False) as data:
            meta = json.loads(str(data["meta"]))
            if meta["version"] != 1:
                raise ValueError("Unsupported watercolour version")
            h, w = data["water"].shape
            page = cls(w, h, paper=meta["paper"], roughness=meta["roughness"], seed=meta["seed"])
            page._stroke = _integer(meta["stroke"])

            def plane(key):
                field = data[key]
                if (field.dtype != np.float32 or field.shape != (h, w) or
                        not np.isfinite(field).all() or (field < 0).any()):
                    raise ValueError(f"Invalid watercolour data in {key}")
                return field

            page.water = plane("water")
            page.moisture = plane("moisture")
            for i, spec in enumerate(meta["pigments"]):
                page._paints[Pigment(**spec)] = plane(f"p{i}_0"), plane(f"p{i}_1")
        return page
