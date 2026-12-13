"""What is wrong with a car's trace, found without a build, in words that say what to change.

``problems`` reads ``references/<car>/contours.json`` alone. ``tools/trace.py``
adds how far each line lies from an edge of its picture, and draws the trace.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from vehicles.contours import LINES

__all__ = ['measured_size', 'problems', 'scale_advice']

#: How far out a figure may be before the gate fails it.
WITHIN = 0.05
#: How far a boot lid's traced line may stand above the back window's foot, metres.
LID_RISE = 0.08
#: The least the back window's foot stands behind the side windows of a car with a boot, metres: the rear pillar.
PILLAR = 0.15


def measured_size(trace: Mapping) -> dict[str, float]:
    """``length``, ``wheelbase`` and ``height`` of the car the trace draws, metres."""
    lines, mpp = trace['lines'], trace['mpp']
    xs = [x for name in ('nose', 'tail', 'front bumper', 'rear bumper') for x, _y in lines[name]]
    crowns = [min(lines[end + ' arch'], key=lambda point: point[1])[0] for end in ('front', 'rear')]
    return {'length': (max(xs) - min(xs)) * mpp, 'wheelbase': (crowns[1] - crowns[0]) * mpp,
            'height': (trace['ground_py'] - min(y for _x, y in lines['roof'])) * mpp}


def scale_advice(measured: Mapping[str, float], size: Mapping[str, float], mpp: float) -> str:
    """What to change where the trace's size is not the type's: another ``mpp``, or, where no scale brings all three figures
    within a twentieth, the figures the picture shows for ``SIZE``. Empty where they agree."""
    ratios = {key: measured[key] / size[key] for key in ('length', 'wheelbase', 'height')}
    if all(abs(ratio - 1) <= WITHIN for ratio in ratios.values()):
        return ''
    least, most = (1 - WITHIN) / min(ratios.values()), (1 + WITHIN) / max(ratios.values())
    said = ', '.join('%s %.2f of %.2f' % (key, measured[key], size[key]) for key in ratios)
    if least <= most:
        return 'size: %s. Set "mpp" to %.5f.' % (said, mpp * 0.5 * (least + most))
    return ('size: %s. No "mpp" fits all three, so the picture wins: set SIZE to length=%.2f, wheelbase=%.2f, height=%.2f.'
            % (said, measured['length'], measured['wheelbase'], measured['height']))


def problems(trace: Mapping, size: Mapping[str, float], body: str, picture: tuple[int, int]) -> list[str]:
    """Each thing wrong with ``trace`` for a car of ``body`` whose type measures ``size``, its picture ``(width, height)``."""
    lines = trace.get('lines', {})
    lid = body in ('saloon', 'coupe')
    said = [name for name in ('picture', 'mpp', 'nose_px', 'ground_py') if name not in trace]
    if said:
        return ['the trace has no "%s".' % '", "'.join(said)]
    untraced = [name for name in LINES if len(lines.get(name, ())) < 2 and not (name == 'deck' and body == 'estate')]
    if untraced:
        return ["trace '%s', two points or more." % name for name in untraced]
    wide, high = picture
    out = ["'%s' has a point outside the picture, which is %d x %d." % (name, wide, high)
           for name, line in lines.items() if any(not (0 <= x < wide and 0 <= y < high) for x, y in line)]
    if np.mean([x for x, _y in lines['nose']]) > np.mean([x for x, _y in lines['tail']]):
        return [*out, 'the car must face left: mirror the picture, then trace it.']
    for end, bumper in (('nose', 'front bumper'), ('tail', 'rear bumper')):
        top = min(y for _x, y in lines[bumper])
        if max(y for _x, y in lines[end]) > top + 8:
            out.append("'%s' runs down past the top of '%s' (y %d): end it where it meets the bumper." % (end, bumper, top))
    if lid:
        header = min(lines['backlight'], key=lambda point: point[1])[0]
        if max(x for x, _y in lines['roof']) > header + 15:
            out.append("'roof' runs on down the back window: end it at the window's top, x %d." % header)
        foot = max(y for _x, y in lines['backlight'])
        if (foot - min(y for _x, y in lines['deck'])) * trace['mpp'] > LID_RISE:
            out.append("'deck' rises above the foot of the back window (y %d): a boot lid starts there. Draw 'backlight' along the "
                       'rear glass as the side view shows it, from the roof down to the lid, and \'deck\' from its foot back.' % foot)
        low = max(lines['backlight'], key=lambda point: point[1])
        rear = max(x for x, _y in lines['side window'])
        if (low[0] - rear) * trace['mpp'] < PILLAR:
            out.append("'backlight' runs along the back of the 'side window' (which reaches x %d): the back window is behind the "
                       'rear pillar. Trace the outline of the body from the back of the roof down to the boot lid, and move '
                       "'deck' and 'roof' to meet it." % rear)
    roof = sorted(map(tuple, lines['roof']))
    over = [(x, y) for x, y in lines['side window']
            if roof[0][0] <= x <= roof[-1][0] and y < np.interp(x, [p[0] for p in roof], [p[1] for p in roof]) - 2]
    if over:
        out.append("'side window' goes above the roof at (%d, %d): trace the top of the glass." % over[0])
    advice = scale_advice(measured_size(trace), size, trace['mpp'])
    return [*out, advice] if advice else out
