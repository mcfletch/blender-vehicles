"""sheet.py TAG: compare-TAG.jpg (three views beside the references) and ws-compare-TAG.png (windshield crop)."""
import sys
from PIL import Image
tag = sys.argv[1]
B = '/tmp/claude-1000/s/634035422282/scratchpad/blender/'
def onwhite(p):
    im = Image.open(p).convert('RGBA'); w = Image.new('RGBA', im.size, 'white'); w.alpha_composite(im); return w.convert('RGB')
ref = lambda k: Image.open(B + 'ref/coupe50.view%d.png' % k).convert('RGB')
ims = [ref(0), onwhite(B + 'out/v0-%s.png' % tag), ref(2), onwhite(B + 'out/v2-%s.png' % tag), ref(1), onwhite(B + 'out/side-%s.png' % tag)]
ims = [im.crop((0, 250, 1024, 800)) for im in ims]
W = Image.new('RGB', (2048, 1650))
for i, im in enumerate(ims):
    W.paste(im, ((i % 2) * 1024, (i // 2) * 550))
W.save(B + 'out/compare-%s.jpg' % tag, quality=88)
a = ref(0).crop((300, 260, 720, 480)).resize((840, 440))
b = onwhite(B + 'out/v0-%s.png' % tag).crop((300, 260, 720, 480)).resize((840, 440))
W = Image.new('RGB', (840, 880), 'white'); W.paste(a, (0, 0)); W.paste(b, (0, 440)); W.save(B + 'out/ws-compare-%s.png' % tag)
