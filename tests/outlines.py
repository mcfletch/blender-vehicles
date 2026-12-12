"""Run inside Blender: build a car and write what :func:`vehicles.checks.measure` finds, as JSON.

    blender -b --factory-startup -P tests/outlines.py -- <car> <out.json>
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


def main(name: str, out: str) -> None:
    from vehicles.build import build
    from vehicles.checks import measure, watching

    with watching() as early:
        car, _body = build(name)
    pathlib.Path(out).write_text(json.dumps(measure(car, early)))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
