"""Draws the two seamless tiles of the site: tatami mat and board wood."""
import math, random, sys
from pathlib import Path
from PIL import Image

out = Path(sys.argv[1])
random.seed(7)

def smooth(n, spread, keep=0.35):
    """n random offsets, lightly blurred and wrapping around."""
    v = [random.uniform(-spread, spread) for _ in range(n)]
    return [v[i] * (1 - keep) + (v[i - 1] + v[(i + 1) % n]) * keep / 2 for i in range(n)]

def clamp(c):
    return tuple(max(0, min(255, round(x))) for x in c)

# tatami: columns of horizontal straw with a soft seam between them
W, H, COL = 232, 480, 58
im = Image.new("RGB", (W, H))
base = (176, 186, 138)
for c in range(W // COL):
    rows = smooth(H, 26)
    for y in range(H):
        band = rows[y - y % 2] + 7 * math.sin(2 * math.pi * y / 160 + c * 2.1)
        for x in range(COL):
            edge = -20 * max(0, 1 - min(x, COL - 1 - x) / 6)
            d = band + edge + random.uniform(-5, 5) + (4 if c % 2 else 0)
            im.putpixel((c * COL + x, y), clamp((base[0] + d, base[1] + d, base[2] + d * 0.8)))
im.save(out / "tatami.jpg", quality=82)

# wood: fine vertical grain
W, H = 320, 320
im = Image.new("RGB", (W, H))
cols = smooth(W, 9, 0.6)
for x in range(W):
    for y in range(H):
        wave = 2.2 * math.sin(2 * math.pi * y / H + x / 23)
        d = cols[int(x + wave) % W] + random.uniform(-2, 2)
        im.putpixel((x, y), clamp((234 + d * 0.7, 180 + d, 101 + d * 0.8)))
im.save(out / "wood.jpg", quality=82)
