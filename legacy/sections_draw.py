"""sections_draw.py out.png: draw out/sections.json, generated in red and built in blue, 0.4 m by 0.5 m grid."""
import json
import sys

from PIL import Image, ImageDraw

d = json.load(open('/tmp/claude-1000/s/634035422282/scratchpad/blender/out/sections.json'))
image = Image.new('RGB', (2080, 1040), 'white')
draw = ImageDraw.Draw(image)
cw, ch = image.size[0] // 4, image.size[1] // 2
k = cw / 2.2
for i, (px, v) in enumerate(d.items()):
    ox, oy = (i % 4) * cw + cw // 2, (i // 4) * ch + ch - 20
    for z in (0.5, 1.0, 1.5):
        draw.line([(ox - cw // 2 + 4, oy - z * k), (ox + cw // 2 - 4, oy - z * k)], fill=(225, 225, 225))
    for x in (-0.8, -0.4, 0, 0.4, 0.8):
        draw.line([(ox + x * k, oy - 1.75 * k), (ox + x * k, oy)], fill=(225, 225, 225))
    for key, colour, width in (('gen', (192, 57, 43), 1), ('tub', (36, 113, 163), 2)):
        for (x0, z0), (x1, z1) in v[key]:
            draw.line([(ox + x0 * k, oy - z0 * k), (ox + x1 * k, oy - z1 * k)], fill=colour, width=width)
    draw.text((ox - cw // 2 + 6, oy - 1.75 * k), 'px %s  red generated, blue built; grid 0.4 m x 0.5 m' % px, fill='black')
image.save(sys.argv[1])
