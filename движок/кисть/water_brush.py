"""AIbrush strand contact for water, colour and lifting, without oil impasto."""
import numpy as np
from scipy.ndimage import gaussian_filter

from .путь import _путь
from .пряди import _состав
from .укладка import _брызги2


def impression(points, brush, shape, rng, *, motion=False):
    """Return a clipped slice and deposited liquid per unit brush load."""
    width = float(brush.ширина)
    if not np.isfinite(width) or width <= 0:
        raise ValueError("Brush width must be finite and positive")
    path = np.asarray(points, dtype=float)
    if path.ndim != 2 or not len(path) or not 2 <= path.shape[1] <= 7 or not np.isfinite(path).all():
        raise ValueError("Use a non-empty AIbrush path of finite points")
    if path.shape[1] > 2 and ((path[:, 2] < 0) | (path[:, 2] > 1)).any():
        raise ValueError("Pressure must be between 0 and 1")
    if len(path) == 1 and path.shape[1] == 2:
        path = np.column_stack([path, [.85]])
    track = _путь(path, brush, rng)
    hairs = _состав(brush, rng)
    # Allow two pixels beyond the canvas for the engine's subpixel splat.
    margin = width + 3
    x, y = track["x"], track["y"]
    x0, y0 = max(-2, int(x.min()-margin)), max(-2, int(y.min()-margin))
    x1 = min(shape[1]+2, int(x.max()+margin))
    y1 = min(shape[0]+2, int(y.max()+margin))
    if x1 <= x0 or y1 <= y0:
        return None
    group = hairs.гребень
    ink = .7 + .3 * hairs.нагр[group]
    ink *= .6 + .4 * hairs.профиль
    if hairs.есть is not None:
        ink *= hairs.есть[group]
    ink *= 1 - np.clip(brush.сухость, 0, 1) * hairs.x
    ink *= (width / hairs.nm) * track["ds"]
    contact = np.zeros((y1-y0, x1-x0), dtype=np.float32)
    # Limit the size of the temporary strand coordinates on long, broad washes.
    batch = max(1, 250_000 // hairs.nm)
    for start in range(0, len(x), batch):
        part = slice(start, start + batch)
        force = track["p"][part, None]
        spread = (.12 + .88 * force) if brush.форма == "круглая" else (.78 + .22 * force)
        angle = track["угол"][part, None]
        offset = hairs.u * spread
        lag = hairs.отст[group] * .38
        xx = x[part, None] - np.sin(angle)*offset - np.cos(angle)*lag
        yy = y[part, None] + np.cos(angle)*offset - np.sin(angle)*lag
        touch = np.clip(force * 1.24 - .36 * hairs.порог[group], 0, 1)
        speed = np.clip(track["скор"][part, None], .25, 4)
        supply = np.exp(-track["s"][part, None] / (max(.1, brush.запас) * width * 2))
        density = ink * touch * supply / speed**.22
        contact += _брызги2((xx-x0).ravel(), (yy-y0).ravel(), x1-x0, y1-y0, [density.ravel()])[0]
    left, top = max(0, x0), max(0, y0)
    right, bottom = min(shape[1], x1), min(shape[0], y1)
    if right <= left or bottom <= top:
        return None
    mask = contact[top-y0:bottom-y0, left-x0:right-x0]
    # Saturate brush overlap smoothly, including the dwell at a turn.
    hit = np.s_[top:bottom, left:right], -np.expm1(-1.8 * mask)
    if motion:
        return *hit, track
    return hit


def water_contact(mask, width):
    """Clean water wets a slightly wider area than the tips of the bristles."""
    halo = gaussian_filter(mask, .18 * width, mode="constant")
    return .4 * mask + .84 * halo, .71 * halo + .29 * gaussian_filter(mask, .065 * width)


def _transfer(fields, wet, speed, a, b):
    """Move mobile colour across one set of parallel faces, leaving dry gaps intact."""
    gate = np.minimum(wet[a], wet[b])
    # Each cell sends a fraction in just one direction on this axis. Even at
    # a turn it cannot give away more than it holds. The other axis follows.
    forward = np.clip(speed[a], 0, .86) * gate
    backward = np.clip(-speed[b], 0, .86) * gate
    for mass in fields:
        flux = forward * mass[a] - backward * mass[b]
        mass[a] -= flux
        mass[b] += flux


def push_colour(paints, surface, box, contact, track, width, force):
    """Sweep the pressure front along the same curved path that wet the paper."""
    if not force or track["на_месте"]:
        return
    moving = [mobile[box] for mobile, _ in paints.values() if mobile[box].any()]
    if not moving:
        return
    wet = np.clip(surface[box] * 4, 0, 1)
    contact *= wet
    # Resample by distance so a dense gesture has the same reach as a sparse one.
    length = track["L"]
    arc = np.linspace(0, length, max(2, int(np.ceil(length)) + 1))
    x = np.interp(arc, track["s"], track["x"]) - box[1].start
    y = np.interp(arc, track["s"], track["y"]) - box[0].start
    pressure = np.interp(arc, track["s"], track["p"])
    height, breadth = contact.shape
    radius = int(np.ceil(width * 1.6))
    for i, (dx, dy) in enumerate(zip(np.diff(x), np.diff(y))):
        if pressure[i] <= 0:
            continue
        left, right = max(0, int(x[i])-radius), min(breadth, int(x[i])+radius+1)
        top, bottom = max(0, int(y[i])-radius), min(height, int(y[i])+radius+1)
        if left >= right or top >= bottom:
            continue
        region = np.s_[top:bottom, left:right]
        film = wet[region]
        fields = [mass[region] for mass in moving if mass[region].any()]
        if not fields:
            continue
        xx = (np.arange(left, right, dtype=np.float32) - float(x[i])) / width
        yy = (np.arange(top, bottom, dtype=np.float32)[:, None] - float(y[i])) / width
        ux, uy = float(dx), float(dy)
        along = xx * ux + yy * uy
        across = xx * uy - yy * ux
        # The brush pushes forward most strongly near the start of the pull.
        # Colour fans out ahead of the tip and curls back behind it.
        strength = force * pressure[i] * (.94 - .46 * arc[i] / length)
        rate = contact[region] * float(strength) * np.exp(-2.73 * along**2)
        curl = rate * .52 * np.tanh(4 * across) * np.tanh(6 * along)
        _transfer(fields, film, uy * rate - ux * curl, np.s_[:-1, :], np.s_[1:, :])
        _transfer(fields, film, ux * rate + uy * curl, np.s_[:, :-1], np.s_[:, 1:])
