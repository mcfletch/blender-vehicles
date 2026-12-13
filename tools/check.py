"""The gate a car passes before it is done: build it, render it, and say what is wrong, outside Blender.

    python tools/check.py coupe50                    # exit 0 only when every check passes
    python tools/check.py coupe50 --quick            # the checks without the pictures, in seconds
    python tools/check.py coupe50 --view close_seats # only that picture, judging nothing
    python tools/check.py --all --quick              # every car in cars/, several at once

Writes into ``out/<car>/``: ``check.md`` (each check, what was measured and what
to change), ``closeups.jpg`` (nose, tail, dash, seats, and
a cutaway with a figure in the driver's seat), the sheets of
``tools/sheet.py`` and, where the car has ``references/<car>/contours.json``,
``contours.jpg``: each traced line drawn on the reference and on the build,
green where the build has it and red where it does not; and for a convertible
``top.jpg``, its soft top down, half way and up. Blender is found at
``$BLENDER``, or as ``blender`` on the PATH.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from tools import sheet  # noqa: E402  the repository root has to be on the path first
from tools.batch import cars  # noqa: E402
from vehicles.checks import Finding, judge, judge_levels  # noqa: E402
from vehicles.contours import TOP_LINES, lines_for, measure  # noqa: E402
from vehicles.proportion import margin, traced_to_built  # noqa: E402
from vehicles.roundness import has_lid  # noqa: E402

#: A convertible's pictures of its top, as ``vehicles.render.TOPS`` names them.
TOPS = tuple('%s_%s' % (view, pose) for view in ('topside', 'toprear', 'topfront') for pose in ('down', 'half', 'up'))
#: The furthest, in metres, nine tenths of a traced line may be from an edge of the build.
FAR = 0.04


def contours(car: str, out: str) -> list[Finding]:
    """Measure the traced lines of ``car`` against its edge render, and draw ``contours.jpg``."""
    path = os.path.join(HERE, 'references', car, 'contours.json')
    if not os.path.exists(path):
        reason = getattr(importlib.import_module('cars.' + car), 'NO_REFERENCE', '')
        return [Finding('shape compared with a reference', bool(reason), 'NOT COMPARED: %s' % reason if reason else 'no contours.json',
                        'trace references/%s/contours.json from a side picture' % car)]
    with open(path) as handle:
        traced = json.load(handle)
    spec = importlib.import_module('cars.' + car).SPEC
    cabin = spec.cabin
    main = {**traced, 'lines': {name: traced_to_built(points, traced['nose_px'], traced['mpp'], spec.trace_stretch)
                                for name, points in traced['lines'].items()
                                if not (spec.bumper.integral and name.endswith('bumper'))}}
    # the build's picture is wider than the reference's by this much on each side, for a car made longer than its trace
    side = margin(traced['mpp'], spec.trace_stretch)
    main['lines'] = {name: [(px + side, py) for px, py in points] for name, points in main['lines'].items()}
    names = lines_for(cabin.open_top is not None, has_lid(spec), not spec.bumper.integral)
    findings, both = _traced(car, out, main, 'edges.png', names, drawn_on=traced['lines'], side=side)
    if cabin.open_top is not None and cabin.open_top.soft_top is not None:
        top = {**traced, 'lines': {}, **traced.get('top', {})}
        more, raised = _traced(car, out, top, 'edges_top.png', TOP_LINES, 'with the top up, ')
        findings += more
        both = _stacked(both, raised)
    both.save(os.path.join(out, 'contours.jpg'), quality=90)
    return findings


def _stacked(*pictures: Image.Image) -> Image.Image:
    both = Image.new('RGB', (max(p.width for p in pictures), sum(p.height for p in pictures)), 'white')
    y = 0
    for picture in pictures:
        both.paste(picture, (0, y))
        y += picture.height
    return both


def _traced(car: str, out: str, traced: dict, render: str, names: tuple[str, ...],
            where: str = '', drawn_on: dict | None = None, side: int = 0) -> tuple[list[Finding], Image.Image]:
    """The ``names`` lines of one traced picture measured against ``render``, and the drawing of them on both. ``drawn_on``
    is where the lines lie on the reference picture, where the build has them elsewhere."""
    mpp, lines = traced['mpp'], {k: [tuple(p) for p in v] for k, v in traced['lines'].items()}
    untraced = [name for name in names if name not in lines]
    findings = [Finding(where + 'every controlling line traced', not untraced, ', '.join(untraced), 'trace them in contours.json')]
    reference = Image.open(os.path.join(HERE, 'references', car, traced['picture'])).convert('RGB')
    if side:                    # padded to the build's width, the traced lines moved across with it
        reference = ImageOps.expand(reference, (side, 0), 'white')
    path = os.path.join(out, render)
    if not os.path.exists(path) or not lines:
        return findings, reference
    built = sheet.on_white(path).resize(reference.size)
    found = measure(np.asarray(built, 'd') / 255.0, lines)
    drawn = [reference.copy(), built.copy()]
    for name, line in found.items():
        ok = line.far * mpp <= FAR
        findings.append(Finding(where + 'line: ' + name, ok, '%.1f cm, worst near px (%d, %d)' % (100 * line.far * mpp, *line.at),
                                'move the numbers that draw it until the red line lies on an edge'))
        for picture, points in zip(drawn, ([(p[0] + side, p[1]) for p in drawn_on[name]] if drawn_on else lines[name], lines[name])):
            draw = ImageDraw.Draw(picture)
            draw.line(points, fill=(0, 170, 0) if ok else (230, 0, 0), width=2)
            if not ok:
                x, y = line.at
                draw.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(230, 0, 0), width=3)
                draw.text((x + 11, y - 6), name, fill=(150, 0, 0))
    return findings, _stacked(*drawn)


def command(blender: str, car: str, out: str, quick: bool = False, views: list[str] | None = None) -> list[str]:
    """The Blender command that builds ``car`` for the gate: with every picture, or with ``quick`` only the outlines the traced
    lines are measured on, or with ``views`` only those pictures."""
    drawn = ['--render', '--only', *views] if views else ['--edges', '--export'] if quick else ['--render', '--export']
    return [blender, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(HERE, 'tools', 'run.py'), '--',
            car, '--check', '--out', out, *drawn]


def _sheets(car: str, out: str) -> None:
    """The car's pictures gathered into ``sheet.jpg``, ``closeups.jpg`` and, for a convertible, ``top.jpg``."""
    sheet.main([car, '--out', out])
    with open(os.path.join(out, 'report.json')) as handle:
        shot = [os.path.basename(path)[:-4] for path in json.load(handle)['views']]
    names = ('close_nose', 'close_tail', 'close_dash', 'close_seats', 'cutaway', 'doors_open', 'doors_open_right', 'doors_open_slide',
             'doors_open_rear', 'underside')
    closeups = [(name, sheet.on_white(os.path.join(out, name + '.png'))) for name in names if name in shot]
    sheet.grid(closeups, 2, 720).save(os.path.join(out, 'closeups.jpg'), quality=90)
    if importlib.import_module('cars.' + car).SPEC.cabin.open_top is not None:
        tops = [(name, sheet.on_white(os.path.join(out, name + '.png'))) for name in TOPS
                if os.path.exists(os.path.join(out, name + '.png'))]
        if tops:
            sheet.grid(tops, 3, 720).save(os.path.join(out, 'top.jpg'), quality=90)


def _judge(car: str, out: str) -> tuple[int, str]:
    """Judge what the build measured and write ``check.md``. Returns the exit status and what to print."""
    with open(os.path.join(out, 'measure.json')) as handle:
        found = json.load(handle)
    module = importlib.import_module('cars.' + car)
    with open(os.path.join(out, 'report.json')) as handle:
        report = json.load(handle)
    findings = (judge(found, module) + judge_levels(report['triangles'], module.SPEC.coverage, report['fidelity'])
                + contours(car, out))
    failed = [f for f in findings if not f.ok]
    with open(os.path.join(out, 'check.md'), 'w') as handle:
        handle.write('# %s: %d of %d checks fail\n\n' % (car, len(failed), len(findings)))
        for f in findings:
            handle.write('- %s %s: %s%s\n' % ('ok  ' if f.ok else 'FAIL', f.check, f.measured or '-',
                                              '' if f.ok else ' -> ' + f.fix))
    said = ['FAIL %s: %s -> %s' % (f.check, f.measured, f.fix) for f in failed]
    unseen = '; shape NOT compared with any reference' if any('NOT COMPARED' in f.measured for f in findings) else ''
    said.append('check.py: %s: %d of %d checks fail%s; %s' % (car, len(failed), len(findings), unseen, os.path.join(out, 'check.md')))
    return (1 if failed else 0), '\n'.join(said)


def gate(blender: str, car: str, out: str, quick: bool, views: list[str]) -> tuple[int, str]:
    """Build ``car`` and judge it, or with ``views`` render only those pictures. Returns the exit status and what to print."""
    if quick:                   # pictures of an earlier build would be taken for this one's
        for stale in ('sheet.jpg', 'closeups.jpg', 'top.jpg', 'compare.jpg'):
            if os.path.exists(os.path.join(out, stale)):
                os.remove(os.path.join(out, stale))
    ran = subprocess.run(command(blender, car, out, quick, views), capture_output=True, text=True)
    if ran.returncode:
        return 2, '\n'.join((ran.stdout[-4000:], ran.stderr[-4000:], 'check.py: %s: the build failed' % car))
    if views:
        missing = [name for name in views if not os.path.exists(os.path.join(out, name + '.png'))]
        if missing:
            return 2, 'check.py: %s: no such picture: %s' % (car, ', '.join(missing))
        return 0, 'check.py: %s: %s' % (car, ' '.join(os.path.join(out, name + '.png') for name in views))
    if not quick:
        _sheets(car, out)
    return _judge(car, out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='check.py', description=__doc__.splitlines()[0])
    parser.add_argument('car', nargs='*')
    parser.add_argument('--all', action='store_true', help='every car in cars/')
    parser.add_argument('--quick', action='store_true', help='judge without rendering the pictures')
    parser.add_argument('--view', nargs='+', default=[], metavar='NAME', help='only render these pictures, such as close_seats')
    parser.add_argument('--jobs', type=int, default=3, help='cars built at once')
    parser.add_argument('--out', default=None, help='the output directory of the one car; out/<car> by default')
    args = parser.parse_args(argv)
    names = cars() if args.all else args.car
    if not names:
        parser.error('name the cars to check, or give --all')
    if args.out and len(names) > 1:
        parser.error('--out is for one car')
    blender = os.environ.get('BLENDER') or shutil.which('blender')
    if not blender:
        parser.error('set $BLENDER to the Blender executable, or put blender on the PATH')

    def one(car: str) -> tuple[int, str]:
        return gate(blender, car, os.path.abspath(args.out or os.path.join(HERE, 'out', car)), args.quick, args.view)

    status = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for result, said in pool.map(one, names):
            status = max(status, result)
            print(said, flush=True)
    return status


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
