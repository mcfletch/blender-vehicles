"""Start a car from the one nearest to it in shape: ``python tools/new_car.py wagon64 --from muscle68``."""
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


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='new_car.py', description=__doc__.splitlines()[0])
    parser.add_argument('name')
    parser.add_argument('--from', dest='source', required=True, help='the car in cars/ to start from')
    args = parser.parse_args(argv)
    print(new_car(args.name, args.source))
    print('rewrite its docstrings and comments, which still describe %s' % args.source)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
