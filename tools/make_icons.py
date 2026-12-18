#!/usr/bin/env python3
"""Draw the launcher icon and the store icon: Pi-Clock pies at 10:08:38."""
import math, sys
sys.path.insert(0, "tools")
import gen_themes as g
from PIL import Image

def pies(n, mix, f=(0.86, 10.13 / 12, 0.14, 0.63), ss=4):
    N = n * ss
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = im.load(); R = N / 2
    fr = [1, 84 / 109, 59 / 109, 34 / 109]
    for y in range(N):
        for x in range(N):
            dx, dy = x + .5 - R, y + .5 - R; r = math.hypot(dx, dy)
            if r >= R: continue
            a = (math.atan2(dx, -dy) / (2 * math.pi)) % 1; m = 0
            for k in range(4):
                if r < fr[k] * R and a < f[k]: m |= 1 << k
            px[x, y] = g.rgb(mix[m]) + (255,)
    return im.resize((n, n), Image.LANCZOS)

mix = g.table(g.THEMES[0], g.P64)
pies(40, mix).save("resources/drawables/launcher_icon.png")
pies(500, mix).save("store/icon-500.png")
