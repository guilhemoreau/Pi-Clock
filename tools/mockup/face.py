#!/usr/bin/env python3
"""Draw the watch face as the fenix 9 Pro Solar 51 mm shows it: 280 px, 64 colours.

    python3 tools/mockup/face.py Paper "2026-05-19 10:08:42" out.png [scale [order]]

Same rules as source/common/PieFace.mc, colours read from source/mip64/Mix.mc.
The order goes from the outer disc to the centre, d h m s: "smhd" puts the seconds outside.
With a scale, each pixel becomes a cell with its gaps, for macro renders.
"""
import datetime
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
N = 280
RADII = [N / 2 * k for k in (1.0, 0.7706, 0.5413, 0.3119)]
FINE = 4    # samples across a pixel, for the soft edges


def mix(theme):
    text = open(os.path.join(HERE, "../../source/mip64/Mix.mc")).read()
    row = re.search(r"// %s\s*\[([^\]]+)\]" % re.escape(theme), text)[1]
    return [int(c, 16) for c in row.split(",")]


def face(theme, when, order=(0, 1, 2, 3)):
    t = datetime.datetime.fromisoformat(when)
    fs = t.second / 60
    fm = (t.minute + fs) / 60
    days = 366 if t.year % 4 == 0 else 365
    f = [(t.timetuple().tm_yday - 1 + (t.hour + fm) / 24) / days, (t.hour % 12 + fm) / 12, fm, fs]
    lap = [t.year % 2, int(t.hour >= 12), t.hour % 2, t.minute % 2]
    y, x = (np.mgrid[0:N * FINE, 0:N * FINE] + 0.5) / FINE - N / 2
    r, a = np.hypot(x, y), (np.arctan2(x, -y) / (2 * np.pi)) % 1
    mask = np.zeros(x.shape, int)
    for rank, k in enumerate(order):
        swept = (a < f[k]) if lap[k] == 0 else (a >= f[k])
        mask |= (swept & (r <= RADII[rank])).astype(int) << k
    table = np.array([[c >> 16, c >> 8 & 255, c & 255] for c in mix(theme)], float)
    soft = table[mask].reshape(N, FINE, N, FINE, 3).mean((1, 3))
    return (np.round(soft / 85) * 85).astype(np.uint8)      # the screen has four levels for each of red, green and blue


def cells(im, s):
    """A reflective memory display seen from close: a thin gap around each pixel, a finer one between its three stripes."""
    im = im.astype(np.float32)
    grey = im @ np.array([0.3, 0.59, 0.11], np.float32)
    im = im * 0.93 + grey[..., None] * 0.07  # the colours of such a screen are a little calmer than on a monitor
    im *= np.where((im[..., 1] > 1.8 * im[..., 0]) & (im[..., 1] > 1.8 * im[..., 2]), 0.92, 1.0)[..., None]  # pure green most of all
    big = im.repeat(s, 0).repeat(s, 1)
    i = np.arange(N * s) % s
    gap = np.where((i < s * 0.07) | (i >= s * 0.95), 0.62, 1.0)
    stripe = np.where(np.abs((i / s * 3 + 0.5) % 1 - 0.5) < 0.07, 0.93, 1.0)
    big *= (gap[:, None] * (gap * stripe)[None, :])[..., None]
    grain = np.random.default_rng(3).normal(1, 0.018, (N, N, 1)).repeat(s, 0).repeat(s, 1)
    return np.clip(big * grain, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    theme, when, out = sys.argv[1:4]
    order = ["dhms".index(k) for k in sys.argv[5]] if len(sys.argv) > 5 else (0, 1, 2, 3)
    im = face(theme, when, order)
    if len(sys.argv) > 4:
        im = cells(im, int(sys.argv[4]))
    Image.fromarray(im).save(out)
