"""Build one car in Blender with no window, and render it, export it, or both.

    blender -b --factory-startup -P tools/run.py -- coupe50 --render --export

Everything goes in ``out/<car>/``: the views as PNG, ``<car>.glb`` with its
levels of detail, and ``report.json`` with the timings, each node's triangle
count by level and which boolean solver each cut used. ``tools/batch.py`` runs
several cars at once, one Blender each.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='run.py', description=__doc__.splitlines()[0])
    parser.add_argument('car', help='a module in cars/, such as coupe50')
    parser.add_argument('--render', action='store_true', help='render the views')
    parser.add_argument('--export', action='store_true', help='write <car>.glb with its levels of detail')
    parser.add_argument('--check', action='store_true', help='write measure.json and, with --render, the close-ups')
    parser.add_argument('--edges', action='store_true', help='render only the outlines that traced lines are measured on')
    parser.add_argument('--only', nargs='+', default=None, metavar='NAME', help='with --render, only these pictures')
    parser.add_argument('--out', default=None, help='the output directory; out/<car> by default')
    parser.add_argument('--size', type=int, default=1024, help='rendered views are this many pixels square')
    parser.add_argument('--blend', action='store_true', help='also save the built scene as <car>.blend, for looking at in Blender')
    args = parser.parse_args(argv)
    import bpy

    from vehicles import fidelity
    from vehicles.build import build
    from vehicles.checks import measure, watching
    from vehicles.lod import export
    from vehicles.render import render_closeups, render_edges, render_views, wanted

    spec = importlib.import_module('cars.' + args.car).SPEC
    out = os.path.abspath(args.out or os.path.join(HERE, 'out', args.car))
    os.makedirs(out, exist_ok=True)
    report: dict = {'car': args.car}
    started = time.perf_counter()
    with watching() as early:
        car, _body = build(args.car)
    report['build_seconds'] = round(time.perf_counter() - started, 2)
    report['booleans'] = [list(entry[1:]) for entry in car.log if entry[0] == 'boolean']
    if args.check:
        with open(os.path.join(out, 'measure.json'), 'w') as handle:
            json.dump(measure(car, early), handle)
    references = os.path.join(HERE, 'references', spec.name)
    if args.render:
        t = time.perf_counter()
        with wanted(args.only):
            views = render_views(car, out, references if os.path.isdir(references) else None, args.size)
            if args.check:
                views += render_closeups(car, out)
        report['views'] = [path for path in views if args.only is None or os.path.basename(path)[:-4] in args.only]
        report['render_seconds'] = round(time.perf_counter() - t, 2)
    if args.edges or (args.render and args.check and args.only is None):
        render_edges(car, out, references)
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, args.car + '.blend'))
    if args.export:
        t = time.perf_counter()
        path = os.path.join(out, args.car + '.glb')
        report['triangles'] = export(car, path)
        report['glb'] = path
        report['glb_bytes'] = os.path.getsize(path)
        report['export_seconds'] = round(time.perf_counter() - t, 2)
        if args.check:
            t = time.perf_counter()
            report['fidelity'] = fidelity.measure(car)
            report['fidelity_seconds'] = round(time.perf_counter() - t, 2)
        if args.render:
            from vehicles.lod import show_level
            from vehicles.render import render_levels
            report['level_views'] = render_levels(car, out, len(spec.levels) + 1, show_level)
    with open(os.path.join(out, 'report.json'), 'w') as handle:
        json.dump(report, handle, indent=1)
    print('run.py: %s done in %.1f s; %s' % (args.car, time.perf_counter() - started, os.path.join(out, 'report.json')))
    return 0


if __name__ == '__main__':
    arguments = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    code = main(arguments)
    sys.exit(code)
