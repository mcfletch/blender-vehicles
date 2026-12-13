"""The roof's traced line against the back window's, for a derived car. No Blender here.

The ``roof`` line of a side picture is the car's outline, which on a fastback
runs on from the roof down over the glass. :class:`~vehicles.spec.Cabin` wants
the roof to end at the window's header.
"""
from __future__ import annotations

from collections.abc import Sequence

from vehicles.profile import Point, at

__all__ = ['back_window_under', 'trim_after']

#: How far the outline may stand off the flat glass drawn under it, metres.
BOW = 0.03
#: How far the glass lies under the traced outline: its frame.
UNDER = 0.012


def trim_after(line: Sequence[Point], s: float) -> list[Point]:
    """``line`` ended at ``s``, where it runs on more than 3 cm past it."""
    if line[-1][0] <= s + 0.03:
        return list(line)
    return [*[p for p in line if p[0] < s - 0.02], (s, at(line, s))]


def back_window_under(roof: Sequence[Point], backlight: tuple[Point, Point]) -> tuple[Point, Point] | None:
    """The back window, foot and header, where the ``roof`` line runs on more than 10 cm behind the traced window's foot: the
    glass lies under the outline, from the outline's end up to a header far enough back that the flat glass stays within
    :data:`BOW` of it. None where the traced window reaches the roof's end."""
    (foot_s, _foot_z), (header_s, header_z) = backlight
    end_s, end_z = roof[-1]
    if end_s <= foot_s + 0.1 or end_z >= header_z:
        return None
    foot = (end_s, end_z - UNDER)

    def stands_off(s: float) -> float:
        top = at(roof, s) - UNDER
        return max(at(roof, s + f * (end_s - s)) - UNDER - (top + f * (foot[1] - top)) for f in (0.2, 0.35, 0.5, 0.65, 0.8))

    while stands_off(header_s) > BOW and header_s < end_s - 0.4:
        header_s += 0.02
    return foot, (header_s, at(roof, header_s) - UNDER)
