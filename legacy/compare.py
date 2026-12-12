"""Reference views beside the matching renders: compare.py out.jpg ref0 render0 ref2 render2."""
import sys
from PIL import Image
out, pairs = sys.argv[1], list(zip(sys.argv[2::2], sys.argv[3::2]))
rows = []
for ref, ren in pairs:
    a = Image.open(ref).convert('RGB').crop((0, 200, 1024, 824)).resize((800, 488))
    b = Image.open(ren).convert('RGB').crop((0, 200, 1024, 824)).resize((800, 488))
    r = Image.new('RGB', (1600, 488)); r.paste(a, (0, 0)); r.paste(b, (800, 0)); rows.append(r)
c = Image.new('RGB', (1600, 488 * len(rows)))
for k, r in enumerate(rows):
    c.paste(r, (0, 488 * k))
c.save(out, quality=88)
