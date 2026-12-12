"""A car's pictures on numbered contact sheets, for a reviewer who did not build it.

    python tools/review.py coupe50        # out/coupe50/review1.jpg, review2.jpg, ...

Run after the full gate, ``tools/check.py <car>``, which makes the pictures.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tools import sheet  # noqa: E402  the repository root has to be on the path first

__all__ = ['CELL', 'PICTURES', 'sheets']

#: The pictures a reviewer is shown, in the order they are numbered; a car has those that apply to it.
PICTURES = ('front34', 'rear34', 'front', 'rear', 'side', 'top', 'cockpit', 'close_dash', 'close_seats', 'close_nose',
            'close_tail', 'cutaway', 'doors_open', 'doors_open_right', 'doors_open_slide', 'doors_open_rear', 'underside',
            'topside_up', 'toprear_up', 'topside_half', 'toprear_half', 'level1', 'level2', 'level3')

#: A picture's side on the sheet, pixels, and the sheet's shape.
CELL = 640
COLUMNS, PER_SHEET = 3, 6


def sheets(out: pathlib.Path) -> list[tuple[pathlib.Path, list[tuple[str, pathlib.Path]]]]:
    """Draw ``review<n>.jpg`` from the pictures in ``out``. Returns each sheet's path with its tiles, ``(label, picture)``."""
    found = [out / (name + '.png') for name in PICTURES if (out / (name + '.png')).exists()]
    if not found:
        raise FileNotFoundError('no pictures in %s: run tools/check.py for the car first' % out)
    tiles = [('%d %s' % (k + 1, path.stem), path) for k, path in enumerate(found)]
    made = []
    for n, start in enumerate(range(0, len(tiles), PER_SHEET)):
        these = tiles[start:start + PER_SHEET]
        path = out / ('review%d.jpg' % (n + 1))
        sheet.grid([(label, sheet.on_white(str(picture))) for label, picture in these], COLUMNS, CELL).save(path, quality=88)
        made.append((path, these))
    return made


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='review.py', description=__doc__.splitlines()[0])
    parser.add_argument('car')
    args = parser.parse_args(argv)
    for path, tiles in sheets(HERE / 'out' / args.car):
        print('%s: %s' % (path, ', '.join(label for label, _picture in tiles)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
