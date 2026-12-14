"""The lower body's shape across the car at any station: the side's tumblehome, the fenders standing out from the door line, and
the half section from the floor round the side to the hood or deck. NumPy alone, so the shape can be checked outside Blender."""
from __future__ import annotations

import numpy as np

from vehicles.profile import at, smooth
from vehicles.spec import Body

__all__ = ['PAINT_LIP', 'body_half_width', 'cap_cuts', 'end_inset', 'face', 'fender_offset', 'hood_end', 'hood_patch',
           'raked', 'section', 'stations', 'tumble']

#: A crown this far under the fender crest, in metres, is level with it: the two are read from different tables.
LEVEL = 1e-6
#: The paint left between an opening in the hood and the foot of its crease, metres: a cut along the crease's own edge
#: leaves slivers.
PAINT_LIP = 0.006
#: The least the shoulder lies below the fender crest, in metres: the crest's lip is 22 mm deep.
CREST_CLEAR = 0.035
#: The cell of the grid closing an end of the loft, in metres.
CAP_CELL = 0.02
#: The rows of that grid within :data:`CAP_BAND` under its top, metres: a raked end curves fastest there, and a coarse row
#: leaves the rim ragged once the surface is smoothed.
CAP_FINE, CAP_BAND = 0.005, 0.06


def cap_cuts(low: float, high: float, left: float, right: float, fine: bool = False) -> list[tuple[int, float, float]]:
    """The cuts of the grid closing an end whose outline spans ``low`` to ``high`` and ``left`` to ``right``, in order: each
    ``(axis, value, above)``, a plane at ``value`` across axis 0 (a column) or 2 (a row) through the faces reaching over
    ``above``. With ``fine``, for a painted end that is its own bumper, rows are fine within :data:`CAP_BAND` of the top and
    columns are halved there; the grille and bumpers of other ends cover that band."""
    top = max(low + CAP_CELL, high - CAP_BAND) if fine else np.inf
    rows = np.arange(low + CAP_CELL, high - 0.3 * CAP_CELL, CAP_CELL)
    if fine:
        rows = np.concatenate([rows[rows < top], np.arange(top, high - 0.3 * CAP_FINE, CAP_FINE)])
    columns = np.arange(left + CAP_CELL, right - 0.3 * CAP_CELL, CAP_CELL)
    halves = np.arange(left + 0.5 * CAP_CELL, right - 0.3 * CAP_CELL, CAP_CELL) if fine else []
    return ([(0, float(x), -np.inf) for x in columns] + [(2, float(z), -np.inf) for z in rows]
            + [(0, float(x), top) for x in halves])


def end_inset(body: Body, s: float, radii: tuple[float, float]) -> float:
    """How far a quarter circle of ``radii`` (front, rear) has drawn the surface in at ``s``: the whole radius at the end itself,
    nothing from one radius away."""
    inset = 0.0
    for radius, d in zip(radii, (s, body.length - s)):
        if radius > 0 and d < radius:
            d = max(float(d), 0.0)
            inset = max(inset, radius - (radius ** 2 - (radius - d) ** 2) ** 0.5)
    return float(inset)


def raked(body: Body, s: float, z: float, x: float = 0.0) -> float:
    """Where along the car the point of the loft at ``(x, s, z)`` stands once the nose and the tail are shaped: set back by the
    rake's profile at its end, and by the bow of the end seen from above, both fading to nothing over ``rake_length``."""
    for profile, bow, d, sign in ((body.nose_rake, body.end_bow[0], s, 1), (body.tail_rake, body.end_bow[1], body.length - s, -1)):
        if d < body.rake_length:
            back = at(profile, z) if profile else 0.0
            if bow:
                across = x / at(body.half_width, 0.0 if sign > 0 else body.length)
                back += bow * min(across * across, 1.5)
            s = s + sign * back * (1 - max(d, 0.0) / body.rake_length)
    return float(s)


def face(body: Body, x: float, z: float, tail: bool = False) -> float | None:
    """Where along the car the nose, or the tail, stands at ``x`` from the middle and height ``z``, shaped by the rake, the bow
    and the rounding: where a lamp or a strip on that end sits. None where the car is narrower than ``x`` all the way along."""
    end, inward = (body.length, -1.0) if tail else (0.0, 1.0)
    for d in np.arange(0.0, 0.6, 0.004):
        s = end + inward * float(d)
        half, _marks = section(body, s)
        widths = [x0 + (x1 - x0) * (z - z0) / (z1 - z0) for (x0, z0), (x1, z1) in zip(half, half[1:])
                  if z0 != z1 and min(z0, z1) <= z <= max(z0, z1)]
        if widths and max(widths) >= abs(x):
            return raked(body, s, z, x)
    return None


def stations(body: Body) -> np.ndarray:
    """The ``s`` of each section of the loft: evenly spaced, with more where an end rolls over."""
    even = np.linspace(0.0, body.length, body.stations)
    extra = []
    for end, sign, k in ((0.0, 1, 0), (body.length, -1, 1)):
        radius = max(body.end_round[k], body.plan_round[k])
        if radius > 0:
            extra += [end + sign * radius * (1 - np.cos(a)) for a in np.linspace(0, np.pi / 2, 12)[1:]]
    out = [0.0]
    for s in np.sort(np.concatenate([even[1:], extra])):
        if s - out[-1] > 0.0015:
            out.append(float(s))
    out[-1] = float(body.length)
    return np.array(out)


def tumble(body: Body, share: float) -> float:
    """The body side's width at height ``share`` from sill to shoulder, as a share of the door line: fullest a little below the
    middle, rolling in towards the shoulder and tucking under towards the sill."""
    full, roll, tuck = body.tumble
    if share > full:
        return 1.0 - roll * ((share - full) / (1 - full)) ** 2
    return 1.0 - tuck * ((full - share) / full) ** 2


def fender_offset(body: Body, s: float, z: float) -> float:
    """How far the body stands out from the door line at ``(s, z)``: the front fender, and the rear fender below the sweep."""
    ff, rf = body.front_fender, body.rear_fender
    front = (ff.depth * smooth((ff.end - s) / ff.end_blend) * smooth(s / ff.start_blend) *
             smooth((z - (at(body.shoulder, s) - ff.shoulder_drop)) / ff.shoulder_blend))
    start = body.sweep[0][0]
    if s < start:
        return front
    below = at(body.sweep, s) - z
    depth = rf.depth * (rf.base + (1 - rf.base) * smooth((s - rf.ramp_start) / rf.ramp_length))
    rear = depth * smooth(below / rf.sweep_blend) * smooth((z - rf.floor_z) / rf.floor_blend) * smooth((s - start) / rf.start_blend)
    return max(front, rear)


def body_half_width(body: Body, s: float, z: float) -> float:
    """The body's half-width at ``s``, fenders included, at height ``z``."""
    return at(body.half_width, s) + max(fender_offset(body, s, z), 0.0)


def hood_end(body: Body) -> float | None:
    """How far back the body's hood is pressed, or None where it is not."""
    if body.hood_form is None:
        return None
    if body.hood_form.end is not None:
        return body.hood_form.end
    return body.hood_shut[1] if body.hood_shut is not None else None


def _hood_top(body: Body, s: float, e: float, ze: float, zc: float) -> tuple[list, dict[str, int]]:
    """The top of the section from just inboard of the hood's edge ``(e, ze)`` to the centre line at ``zc``, and where in it
    each pressed line lies."""
    form = body.hood_form
    if form is None:
        return [(f * e, ze + (1 - f * f) * (zc - ze)) for f in (0.9, 0.75, 0.55, 0.3)] + [(0.0, zc)], {}
    reach = hood_end(body)
    back = min(max(s / reach, 0.0), 1.0) if reach else 1.0
    c, r = form.crease_nose + (form.crease - form.crease_nose) * back, form.ridge or 0.3
    shares = (0.5 * (1 + c), c + 0.025, c, c - 0.025, r + 0.075, r + 0.045, r, 0.5 * r, 0.0)
    pressed = smooth((reach - s) / form.fade) if reach else 0.0                                          # not on the deck
    step = pressed * min(form.step, 0.5 * max(zc - ze, 0.0)) if form.ridge else 0.0

    def height(f: float) -> float:
        t = (f - c) / (1 - c)                   # the facet outside the crease leaves it at a slope, so the turn shows
        fall = 1 - form.flat * (f / c) ** 2 if f <= c else (1 - form.flat) * (1 - 0.6 * t - 0.4 * t * t)
        share = (1 - pressed) * (1 - f * f) + pressed * fall
        ridge = min(max((r + 0.045 - f) / 0.045, 0.0), 1.0)
        outside = min(max((f - c) / 0.025, 0.0), 1.0) * (1 - min(max(t, 0.0), 1.0))     # a step, dying out at the edge
        drop = pressed * form.drop
        return ze + share * (zc - step - ze) + step * ridge - drop * outside

    # behind the hood the points lie where a plain top's do, with more between
    plain = (0.9, 0.82, 0.75, 0.65, 0.55, 0.42, 0.3, 0.15, 0.0)
    shares = tuple((1 - pressed) * a + pressed * b for a, b in zip(plain, shares))

    marks = {'hood_crease': 2, 'hood_step': 1}
    if form.ridge:
        marks.update(ridge_foot=5, ridge_top=6)
    return [(f * e, height(f)) for f in shares], marks


def section(body: Body, s: float) -> tuple[list, dict[str, int]]:
    """Half the body's section at ``s``, (x, z) from the middle of the floor round the side to the middle of the hood or deck,
    and the index of each edge that is creased."""
    w = at(body.half_width, s)
    zb, zc, zf = at(body.bottom, s), at(body.crown, s), at(body.fender, s)
    zs = min(at(body.shoulder, s), zf - CREST_CLEAR)       # well under the crest, or its lip cuts through the side
    radius = body.shoulder_radius

    def over(z: float) -> float:
        """How far the shoulder's radius draws the side in at height ``z``: all of it at the crest, none a radius below."""
        d = max(zf - z, 0.0)
        return radius - (radius ** 2 - (radius - d) ** 2) ** 0.5 if d < radius else 0.0

    e = at(body.hood, s) * w
    cx = at(body.fender_x, s) * w
    gap_w, gap_d = body.panel_line
    shelf = min(zf, zc) - at(body.shelf_drop, s)
    ze = shelf + 0.004
    side = [(w * tumble(body, (z - zb) / (zs - zb)) - over(z), z) for z in np.linspace(zb + 0.11, zs - 0.06, 26)]
    lower = [(0.0, zb), (0.4 * w, zb), (0.75 * w, zb), (0.9 * w, zb + 0.012), (0.95 * w, zb + 0.045)] + side
    top = w * tumble(body, 1.0)
    cx -= radius                                            # the crest rolls in by the radius,
    e = min(e, cx - gap_w - 0.004)                          # and the hood's shut line gives way to it
    d = max(cx - e - gap_w, 0.004)       # the shelf between the crest and the shut line narrows to nothing at the cowl
    lip = min(0.03, 0.3 * d)
    corner = max(min(0.5 * (cx - e) - 0.01, 0.75 * d), lip)   # the shelf's outer corner, never outboard of the lip above it
    under = w * tumble(body, (zs - 0.03 - zb) / (zs - zb)) - over(zs - 0.03)
    upper = [(under, zs - 0.03), (top - 0.008 - over(zs), zs), (0.5 * (top - over(zs) + cx), 0.35 * zs + 0.65 * zf),
             (cx, zf), (cx - lip, zf - 0.022), (cx - corner, shelf), (e + gap_w, shelf),
             (e + 0.5 * gap_w, shelf - gap_d), (e, ze)]
    top_points, pressed = _hood_top(body, s, e, ze, zc)
    inner = len(lower) + len(upper)
    upper += top_points
    half = lower + upper
    marks = {'crest': len(lower) + 3, 'groove': len(lower) + 7, 'lip_out': len(lower) + 6, 'lip_in': len(lower) + 8}
    marks.update({key: inner + k for key, k in pressed.items()})
    if body.cowl is not None and zc > zf - LEVEL:
        start, end, blend = body.cowl
        u = smooth((s - start) / blend) * smooth((end - s) / blend)
        k = marks['crest']

        def arch(x: float) -> float:
            return zf + (zc - zf) * (1 - (x / cx) ** 2)

        arched = [(x, arch(x)) for x, _z in half[k:]]
        if body.hood_form is not None:          # the pressed lines carry on across the arch
            arched[inner - k:] = _hood_top(body, s, e, arch(e), zc)[0]
        half[k:] = [(x, (1 - u) * z + u * over) for (x, z), (_x, over) in zip(half[k:], arched)]
    half = [(x + fender_offset(body, s, z) * smooth(((x + radius) / w - 0.80) / 0.12), z) for x, z in half]
    return _round_ends(body, s, half, w, 0.5 * (zb + zs)), marks


def _round_ends(body: Body, s: float, half: list, w: float, waist: float) -> list:
    """``half`` drawn in where an end rolls over: across at the corners, hardly at all inboard of them, so a recess running to
    the end keeps its walls facing across the car, and up and down towards the waist."""
    across = end_inset(body, s, body.plan_round)
    over = end_inset(body, s, body.end_round)
    if not across and not over:
        return half
    top, floor = max(z for _x, z in half), min(z for _x, z in half)
    return [(x - across * min(x / w, 1.0) ** 4, z - over * (z - waist) / (top - waist if z > waist else waist - floor)) for x, z in half]


def hood_patch(body: Body, front: float, inner_end: float, outer_end: float, cols: int, rows: int) -> np.ndarray:
    """The part of the hood's right side between the foot of its pressed crease and its shut line, from ``front`` back to a
    slanting rear edge that reaches ``inner_end`` at the crease and ``outer_end`` on the shut line: ``(cols, rows, 3)``
    points ``(x, s, z)``, columns from the crease outwards and rows from the front, the end shaped."""
    grid = np.zeros((cols, rows, 3))
    for i, across in enumerate(np.linspace(0.0, 1.0, cols)):
        for j, s in enumerate(np.linspace(front, inner_end + (outer_end - inner_end) * across, rows)):
            half, marks = section(body, float(s))
            line = np.array(half[marks['lip_in']:marks['hood_step'] + 1][::-1])
            along = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
            reach = PAINT_LIP + across * (along[-1] - PAINT_LIP)
            x, z = (np.interp(reach, along, line[:, k]) for k in (0, 1))
            grid[i, j] = x, raked(body, float(s), float(z), float(x)), z
    return grid
