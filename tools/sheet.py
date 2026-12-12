"""Contact sheets of a car's renders, run outside Blender with Pillow.

    python tools/sheet.py coupe50            # out/coupe50/sheet.jpg, levels.jpg and, with references, compare.jpg

``sheet.jpg`` holds the standard views; ``levels.jpg`` the levels of detail
side by side; ``compare.jpg`` each reference picture beside the render from its
fitted camera, which is the sheet the drawing is corrected from.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def on_white(path: str) -> Image.Image:
    """A render with a transparent background, laid on white."""
    image = Image.open(path).convert('RGBA')
    white = Image.new('RGBA', image.size, 'white')
    white.alpha_composite(image)
    return white.convert('RGB')


def grid(tiles: list[tuple[str, Image.Image]], columns: int, cell: int = 640) -> Image.Image:
    """``tiles`` (label, picture) in rows of ``columns``, each scaled to ``cell`` pixels square and labelled."""
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * cell, rows * cell), 'white')
    draw = ImageDraw.Draw(sheet)
    for k, (label, image) in enumerate(tiles):
        x, y = (k % columns) * cell, (k // columns) * cell
        sheet.paste(image.resize((cell, cell)), (x, y))
        draw.text((x + 8, y + 6), label, fill=(30, 30, 30))
    return sheet


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('car')
    parser.add_argument('--out', default=None, help='the car\'s output directory; out/<car> by default')
    args = parser.parse_args(argv)
    out = args.out or os.path.join(HERE, 'out', args.car)
    views = [(name, on_white(os.path.join(out, name + '.png'))) for name in ('front34', 'rear34', 'front', 'rear', 'top', 'cockpit')
             if os.path.exists(os.path.join(out, name + '.png'))]
    if views:
        grid(views, 3).save(os.path.join(out, 'sheet.jpg'), quality=88)
    levels = sorted(glob.glob(os.path.join(out, 'level*.png')))
    if levels:
        grid([(os.path.basename(p)[:-4], on_white(p)) for p in levels], len(levels), 512).save(os.path.join(out, 'levels.jpg'), quality=88)
    references = os.path.join(HERE, 'references', args.car)
    pairs = []
    for ref in sorted(glob.glob(os.path.join(references, '%s.view*.png' % args.car))):
        key = ref.rsplit('.view', 1)[1][:-4]
        render = os.path.join(out, 'view%s.png' % key) if key != '1' else os.path.join(out, 'side.png')
        if os.path.exists(render):
            pairs += [('reference view%s' % key, Image.open(ref).convert('RGB')), ('built', on_white(render))]
    if pairs:
        grid(pairs, 2, 720).save(os.path.join(out, 'compare.jpg'), quality=88)
    print('sheet.py: %d views, %d levels, %d comparisons in %s' % (len(views), len(levels), len(pairs) // 2, out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
