"""The gate a car passes before it is done: build it, render it, and say what is wrong, outside Blender.

    python tools/check.py coupe50        # exit 0 only when every check passes

Writes into ``out/<car>/``: ``check.md`` (each check, what was measured and what
to change), ``closeups.jpg`` (nose, tail, dash, seats, and
a cutaway with a figure in the driver's seat), the sheets of
``tools/sheet.py`` and, where the car has ``references/<car>/contours.json``,
``contours.jpg``: each traced line drawn on the reference and on the build,
green where the build has it and red where it does not. Blender is found at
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

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from tools import sheet  # noqa: E402  the repository root has to be on the path first
from vehicles.checks import Finding, judge  # noqa: E402
from vehicles.contours import measure, required  # noqa: E402
from vehicles.roundness import has_lid  # noqa: E402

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
    mpp, lines = traced['mpp'], {k: [tuple(p) for p in v] for k, v in traced['lines'].items()}
    untraced = [name for name in required(has_lid(importlib.import_module('cars.' + car).SPEC)) if name not in lines]
    findings = [Finding('every controlling line traced', not untraced, ', '.join(untraced), 'trace them in contours.json')]
    reference = Image.open(os.path.join(HERE, 'references', car, traced['picture'])).convert('RGB')
    built = sheet.on_white(os.path.join(out, 'edges.png')).resize(reference.size)
    found = measure(np.asarray(built, 'd') / 255.0, lines)
    drawn = [reference.copy(), built.copy()]
    for name, line in found.items():
        ok = line.far * mpp <= FAR
        findings.append(Finding('line: ' + name, ok, '%.1f cm, worst near px (%d, %d)' % (100 * line.far * mpp, *line.at),
                                'move the numbers that draw it until the red line lies on an edge'))
        for picture in drawn:
            draw = ImageDraw.Draw(picture)
            draw.line(lines[name], fill=(0, 170, 0) if ok else (230, 0, 0), width=2)
            if not ok:
                x, y = line.at
                draw.ellipse((x - 9, y - 9, x + 9, y + 9), outline=(230, 0, 0), width=3)
                draw.text((x + 11, y - 6), name, fill=(150, 0, 0))
    both = Image.new('RGB', (reference.width, 2 * reference.height), 'white')
    for k, picture in enumerate(drawn):
        both.paste(picture, (0, k * reference.height))
    both.save(os.path.join(out, 'contours.jpg'), quality=90)
    return findings


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='check.py', description=__doc__.splitlines()[0])
    parser.add_argument('car')
    parser.add_argument('--out', default=None, help='the output directory; out/<car> by default')
    args = parser.parse_args(argv)
    out = os.path.abspath(args.out or os.path.join(HERE, 'out', args.car))
    blender = os.environ.get('BLENDER') or shutil.which('blender')
    if not blender:
        parser.error('set $BLENDER to the Blender executable, or put blender on the PATH')
    command = [blender, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(HERE, 'tools', 'run.py'), '--',
               args.car, '--render', '--check', '--out', out]
    ran = subprocess.run(command, capture_output=True, text=True)
    if ran.returncode:
        print(ran.stdout[-4000:], ran.stderr[-4000:], sep='\n')
        print('check.py: the build failed')
        return 2
    sheet.main([args.car, '--out', out])
    with open(os.path.join(out, 'report.json')) as handle:
        shot = [os.path.basename(path)[:-4] for path in json.load(handle)['views']]
    names = ('close_nose', 'close_tail', 'close_dash', 'close_seats', 'cutaway', 'doors_open', 'doors_open_right', 'doors_open_slide',
             'doors_open_rear', 'underside')
    closeups = [(name, sheet.on_white(os.path.join(out, name + '.png'))) for name in names if name in shot]
    sheet.grid(closeups, 2, 720).save(os.path.join(out, 'closeups.jpg'), quality=90)
    with open(os.path.join(out, 'measure.json')) as handle:
        found = json.load(handle)
    findings = judge(found, importlib.import_module('cars.' + args.car)) + contours(args.car, out)
    failed = [f for f in findings if not f.ok]
    with open(os.path.join(out, 'check.md'), 'w') as handle:
        handle.write('# %s: %d of %d checks fail\n\n' % (args.car, len(failed), len(findings)))
        for f in findings:
            handle.write('- %s %s: %s%s\n' % ('ok  ' if f.ok else 'FAIL', f.check, f.measured or '-',
                                              '' if f.ok else ' -> ' + f.fix))
    for f in failed:
        print('FAIL %s: %s -> %s' % (f.check, f.measured, f.fix))
    unseen = '; shape NOT compared with any reference' if any('NOT COMPARED' in f.measured for f in findings) else ''
    print('check.py: %s: %d of %d checks fail%s; %s' % (args.car, len(failed), len(findings), unseen, os.path.join(out, 'check.md')))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
