"""Check a car's trace before building it. ``python tools/trace.py hatch79`` takes a few seconds, needs no Blender, prints what
is wrong and draws ``out/hatch79/trace.jpg``, the trace on its picture with each line named. Exit status 1 where anything is."""
from __future__ import annotations

import argparse
import ast
import importlib
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from vehicles.contours import measure  # noqa: E402  the repository root has to be on the path first
from vehicles.tracecheck import problems  # noqa: E402

__all__ = ['check', 'stated']

#: Pixels a traced line may lie from its picture's edge, in the middle and over nine tenths of it, before it is said.
MIDDLE, FAR = 3.0, 8.0


def stated(source: str) -> tuple[dict[str, float], str]:
    """``SIZE`` and the body a car module's ``source`` states, read without running it."""
    size: dict[str, float] = {}
    body = ''
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            values = {word.arg: word.value.value for word in node.keywords if isinstance(word.value, ast.Constant)}
            if node.func.id == 'dict' and {'length', 'wheelbase', 'height'} <= set(values):
                size = values
            elif node.func.id == 'Choices':
                body = values.get('body', '')
    return size, body


def check(car: str, root: pathlib.Path = HERE) -> list[str]:
    """What is wrong with the trace of ``car``; draws ``out/<car>/trace.jpg`` where there is a picture to draw it on."""
    module, references = root / 'cars' / car / '__init__.py', root / 'references' / car
    if not module.exists():
        return ['there is no cars/%s: start it with tools/new_car.py %s.' % (car, car)]
    size, body = stated(module.read_text())
    if not all(size.get(key) for key in ('length', 'wheelbase', 'height')) or body in ('', '?'):
        return ['state SIZE and CHOICES in cars/%s/__init__.py first.' % car]
    try:
        trace = json.loads((references / 'contours.json').read_text())
        picture = Image.open(references / trace['picture']).convert('RGB')
    except (OSError, ValueError, KeyError) as error:
        return ['references/%s/contours.json cannot be read with its picture: %s' % (car, error)]
    said = problems(trace, size, body, picture.size)
    lines = {name: line for name, line in trace.get('lines', {}).items() if len(line) > 1}
    off = {name: found for name, found in measure(np.asarray(picture, 'f') / 255, lines).items()
           if found.middle > MIDDLE or found.far > FAR}
    said += ["'%s' is off its edge by %.0f px near (%.0f, %.0f): look at trace.jpg there." % (name, found.far, *found.at)
             for name, found in off.items()]
    drawing = ImageDraw.Draw(picture)
    for name, line in lines.items():
        colour = (220, 0, 0) if name in off else (0, 150, 0)
        drawing.line([tuple(point) for point in line], fill=colour, width=1)
        drawing.text((line[len(line) // 2][0] + 3, line[len(line) // 2][1] - 11), name, fill=colour)
    (root / 'out' / car).mkdir(parents=True, exist_ok=True)
    picture.save(root / 'out' / car / 'trace.jpg', quality=90)
    if not said:
        try:
            importlib.import_module('cars.%s' % car)          # the car is derived from the trace as it is imported
        except (ValueError, KeyError, IndexError) as error:
            said = ['the car cannot be derived from this trace: %s' % error]
    return said


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='trace.py', description=__doc__.splitlines()[0])
    parser.add_argument('car')
    car = parser.parse_args(argv).car
    said = check(car)
    for line in said:
        print('- ' + line)
    print('trace.py: %s: %s; see out/%s/trace.jpg' % (car, '%d to correct' % len(said) if said else 'nothing to correct', car))
    return 1 if said else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
