"""Start a car. ``python tools/new_car.py hatch79`` writes a car derived from its trace (:mod:`vehicles.derive`), for a saloon,
coupe, hatchback or estate; ``--from muscle68`` copies the car nearest in shape, for one that is drawn by hand."""
from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent.parent


def new_car(name: str, source: str, root: pathlib.Path = HERE) -> pathlib.Path:
    """Copy ``cars/<source>`` under ``root`` to ``cars/<name>``, renamed throughout. Returns the new package."""
    if not re.fullmatch(r'[a-z]+[0-9]{2}', name):
        raise ValueError('name a car for what it is and its year, such as wagon64: %r' % name)
    old, new = root / 'cars' / source, root / 'cars' / name
    if not (old / '__init__.py').exists():
        raise ValueError('no car %r to copy' % source)
    if new.exists():
        raise ValueError('%s already exists' % new)
    shutil.copytree(old, new, ignore=shutil.ignore_patterns('__pycache__'))
    for path in new.glob('*.py'):
        text = path.read_text().replace('cars.%s' % source, 'cars.%s' % name).replace("name='%s'" % source, "name='%s'" % name)
        text = re.sub(r"prefix='[a-z0-9]+'", "prefix='%s'" % name.rstrip('0123456789'), text)
        # the choices and the size are the new car's to state: it does not build until it has
        text = re.sub(r"\b(?:seat_style|upholstery|headrests|wheel_style|shifter|pedals)=(?:'[^']*'|\w+),[ \t]*", '', text)
        text = re.sub(r"(#:[^\n]*\n)*SIZE = [^\n]*\n\n?", '', text)
        # why the source car has no pictures is not why this one has none
        text = re.sub(r"(#:[^\n]*\n)?NO_REFERENCE = [^\n]*\n\n?", '', text)
        path.write_text(text)
    return new


_MODULE = '''"""NAME: WHAT IT IS, ITS DOORS AND DECADE, drawn from a side picture.

The car is derived from ``references/NAME/contours.json`` and the choices below
(:mod:`vehicles.derive`).

Hallmarks of the type, five or more:
"""
from __future__ import annotations

import json
import pathlib

from vehicles.derive import Choices, load
from vehicles.profile import Picture

__all__ = ['CHOICES', 'PICTURE', 'SIZE', 'SPEC']

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=0, wheelbase=0, height=0)

#: body: saloon, coupe, hatchback, estate or utility. doors: 2 or 4. paint: '#rrggbb'. power='electric' for an electric car,
#: roof='#rrggbb' for a roof of another colour. For the rest see vehicles.derive.Choices.
CHOICES = Choices(body='?', doors=0, year=0, paint='?', size=SIZE)

SPEC = load('NAME', CHOICES)
_TRACE = json.loads((pathlib.Path(__file__).parents[2] / 'references' / 'NAME' / 'contours.json').read_text())
PICTURE = Picture(_TRACE['mpp'], _TRACE['nose_px'] + SPEC.trace_offset / _TRACE['mpp'], _TRACE['ground_py'])
'''

_FITTINGS = '''"""NAME wears the standard lamps and fuel flap."""
from cars.NAME import CHOICES
from vehicles.standard import fittings as _standard

__all__ = ['fittings']

fittings = _standard(CHOICES)
'''


def derived_car(name: str, root: pathlib.Path = HERE) -> pathlib.Path:
    """Write ``cars/<name>`` under ``root`` as a car derived from its trace. Returns the new package."""
    if not re.fullmatch(r'[a-z]+[0-9]{2}', name):
        raise ValueError('name a car for what it is and its year, such as hatch79: %r' % name)
    new = root / 'cars' / name
    if new.exists():
        raise ValueError('%s already exists' % new)
    new.mkdir(parents=True)
    (new / '__init__.py').write_text(_MODULE.replace('NAME', name))
    (new / 'fittings.py').write_text(_FITTINGS.replace('NAME', name))
    return new


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='new_car.py', description=__doc__.splitlines()[0])
    parser.add_argument('name')
    parser.add_argument('--from', dest='source', help='copy the car in cars/ nearest in shape instead of deriving one')
    args = parser.parse_args(argv)
    if args.source is None:
        print(derived_car(args.name))
        print('trace references/%s/contours.json, then state SIZE and CHOICES in its module' % args.name)
    else:
        print(new_car(args.name, args.source))
        print('rewrite its docstrings and comments, which still describe %s' % args.source)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
