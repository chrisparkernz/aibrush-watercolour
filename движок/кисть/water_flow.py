"""Conservative sheet flow. All rates are per simulation tick and pixel.

The film carries paint. Capillary water in the sheet makes fibres easier to wet
but cannot drag pigment through the back of the paper. Every interface is
visited once, including at a cropped wet region. There is no wrap at edges.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, minimum_filter1d, uniform_filter, uniform_filter1d

FACES = ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :]))


def paper_tooth(shape, seed, roughness):
    """A fixed mixture of fine grain and larger undulations in the fibres."""
    if not roughness:
        return np.zeros(shape, np.float32)
    rng = np.random.default_rng(seed)
    grain = np.zeros(shape, np.float32)
    for sigma, weight in [(.45, .47), (1.4, .32), (4.0, .21)]:
        noise = gaussian_filter(rng.standard_normal(shape, dtype=np.float32), sigma)
        grain += weight * (noise - noise.mean()) / max(noise.std(), 1e-6)
    return np.tanh(grain) * roughness


def region(water, moisture):
    """Include a halo for new flow and the evaporation front."""
    rows = np.flatnonzero(water.any(axis=1) | moisture.any(axis=1))
    if not len(rows):
        return None
    cols = np.flatnonzero(water.any(axis=0) | moisture.any(axis=0))
    return np.s_[max(0, rows[0]-2):rows[-1]+3, max(0, cols[0]-2):cols[-1]+3]


def _interfaces(film, damp, tooth, rim):
    # At most 0.24 leaves through each of four faces. Simultaneous updates
    # therefore leave every cell non-negative, even at a sharp wet front.
    saturation = np.minimum(1, film * 4 + damp * 2)
    pressure = film + 0.006 * tooth * saturation
    resistance = .018 + .982 * saturation
    mobile = np.minimum(1, film * 5)
    for a, b in FACES:
        delta = pressure[a] - pressure[b]
        flow = np.clip(.22 * delta, -.22 * film[b], .22 * film[a])
        flow *= np.where(flow > 0, resistance[b], resistance[a])
        # Absorbed water wicks into neighbouring dry fibres.
        wick = .105 * (damp[a] - damp[b])
        # Deposit pins to the evaporating rim. Pigment grains settle faster
        # in hollows and can drift differently even in the same wash.
        contact = np.minimum(mobile[a], mobile[b])
        diffusion = .148 * contact
        edge = .32 * (rim[b] - rim[a]) * contact
        downhill = .061 * (tooth[a] - tooth[b]) * contact
        forward = np.maximum(flow, 0) / np.maximum(film[a], 1e-8) + diffusion
        back = np.maximum(-flow, 0) / np.maximum(film[b], 1e-8) + diffusion
        yield a, b, flow, wick, forward, back, edge, downhill


def _wet_fibres(film):
    # Wider exchange through continuous wet fibres. Each endpoint must have
    # wet neighbours halfway along the span so a dry stripe stops the flow.
    if film.max() < .21:
        return
    mobile = np.clip((film - .2) * 2.2, 0, 1)
    for axis in (0, 1):
        access = minimum_filter1d(mobile, 5, axis=axis)
        yield axis, access, uniform_filter1d(access, 9, axis=axis)


def tick(surface, absorbed, tooth, paints):
    """Advance film, paper moisture and all pigments from the same initial state."""
    box = region(surface, absorbed)
    if box is None:
        return False
    film, damp, grain = surface[box], absorbed[box], tooth[box]
    wet = np.minimum(1, film * 10)
    rim = wet * (1 - uniform_filter(wet, size=5, mode="nearest"))
    faces = tuple(_interfaces(film, damp, grain, rim))
    for a, b, flow, wick, *_ in faces:
        film[a] -= flow
        film[b] += flow
        damp[a] -= wick
        damp[b] += wick

    capacity = .38 - .026 * grain
    uptake = np.minimum(film, .16 * np.maximum(0, capacity - damp))
    film -= uptake
    damp += uptake
    # Evaporation is faster where part of the neighbouring paper is dry.
    np.maximum(0, film - (.021 + .014 * rim), out=film)
    np.maximum(0, damp - .013, out=damp)
    dry = film <= 0
    fibres = tuple(_wet_fibres(film))
    for pigment, (suspended, bonded) in paints.items():
        moving = suspended[box]
        if not moving.any():
            continue
        change = np.zeros_like(moving)
        g = pigment.granulation
        for a, b, _, _, forward, back, edge, downhill in faces:
            bias = edge + g * downhill
            fraction_ab = np.clip(forward + .5 * bias, 0, .24)
            fraction_ba = np.clip(back - .5 * bias, 0, .24)
            transfer = moving[a] * fraction_ab - moving[b] * fraction_ba
            change[a] -= transfer
            change[b] += transfer
        moving += change
        # Pairwise exchange with symmetric weights, evaluated by two line
        # filters. Each pixel gives exactly what its neighbours receive.
        for axis, access, neighbours in fibres:
            available = moving * access
            received = uniform_filter1d(available, 9, axis=axis) * access
            moving += (.56 - .19 * g) * (received - available * neighbours)
            np.maximum(moving, 0, out=moving)  # round-off at empty fibres
        rate = .009 + .031 * pigment.staining + .043 * g * (1 - grain)
        settled = np.where(dry, moving, moving * (rate + .12 * rim + .28 * uptake))
        bonded[box] += settled
        moving -= settled
    return True
