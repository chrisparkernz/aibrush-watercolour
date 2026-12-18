"""AIbrush strand contact for water, colour and lifting, without oil impasto."""
import numpy as np

from .путь import _путь
from .пряди import _состав
from .укладка import _брызги2


def impression(points, brush, shape, rng):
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
    return np.s_[top:bottom, left:right], -np.expm1(-1.8 * mask)
