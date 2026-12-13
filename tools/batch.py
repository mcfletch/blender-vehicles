"""Build several cars at once, each in its own headless Blender.

    python tools/batch.py coupe50 muscle68 --render --export      # the named cars
    python tools/batch.py --all --export --jobs 4                 # every package in cars/

Each car's own arguments are those of ``tools/run.py``; its output, and the
lines Blender printed, are in ``out/<car>/``. One build takes one core for
most of its run, so ``--jobs`` defaults to the number of cores less one.
Blender is ``$BLENDER``, or ``blender`` on the PATH.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from tools import find_blender  # noqa: E402  the repository root has to be on the path first


def cars() -> list[str]:
    """Every car package in ``cars/``."""
    root = os.path.join(HERE, 'cars')
    return sorted(name for name in os.listdir(root) if os.path.isfile(os.path.join(root, name, '__init__.py')))


def run(blender: str, car: str, passed: list[str]) -> tuple[str, int, float]:
    """Build ``car`` with ``tools/run.py``. Returns the car, Blender's exit status and the seconds it took."""
    out = os.path.join(HERE, 'out', car)
    os.makedirs(out, exist_ok=True)
    started = time.perf_counter()
    with open(os.path.join(out, 'blender.log'), 'w') as log:
        command = [blender, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(HERE, 'tools', 'run.py'), '--', car]
        status = subprocess.call([*command, *passed], stdout=log, stderr=subprocess.STDOUT)
    return car, status, time.perf_counter() - started


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='batch.py', description=__doc__.split('\n')[0])
    parser.add_argument('car', nargs='*')
    parser.add_argument('--all', action='store_true', help='every car in cars/')
    parser.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    args, passed = parser.parse_known_args(argv)
    names = cars() if args.all else args.car
    if not names:
        parser.error('name the cars to build, or give --all')
    blender = find_blender.find()
    if not blender:
        parser.error(find_blender.MISSING)
    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for car, status, seconds in pool.map(lambda name: run(blender, name, passed), names):
            failed += status != 0
            print('%-12s %s in %5.1f s  out/%s/blender.log' % (car, 'ok    ' if status == 0 else 'FAILED', seconds, car))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
