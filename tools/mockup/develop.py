# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "pillow", "OpenEXR"]
# ///
"""The darkroom: turns the negatives of watch.py (linear EXR) into prints with the look of medium format film.

    uv run tools/mockup/develop.py store/mockups/negatives/*.exr --to store/mockups [--set grain=0.02 fringe=0]

The order is the one of a camera: lens, film, print. Lengths are shares of the long side, so any size gives the same picture.
Every step can be changed or turned off (0) with --set.
"""
import argparse
import zlib
from pathlib import Path

import numpy as np
import OpenEXR
from PIL import Image, ImageCms
from scipy.fft import irfft2, next_fast_len, rfft2
from scipy.ndimage import map_coordinates

LOOK = dict(
    # lens
    exposure=0.0,       # stops
    fringe=0.00026,     # lateral chromatic aberration: red is larger, blue smaller, by this share at the corners
    corners=0.00022,    # softness at the corners, sigma
    falloff=0.16,       # light lost at the corners
    # film
    halation=0.010,     # light that goes through the film and comes back, red first
    bloom=0.008,        # light spread by the glass
    shoulder=0.58,      # where the highlights start to roll off: lower keeps more in the bright metal
    presence=0.10,      # local contrast in the midtones: the depth of a large negative
    stock=0.30,         # how much of the film stock's colours
    black=0.010,        # a print has no pure black
    # grain: sigma of one clump (0.00016 is half a pixel at 3200), strength in the shadows, midtones and highlights
    # (the recipe of LAB/Image processor: 0.8, 0.5, 0.1), share that differs between the three colour layers
    grain=0.022, clump=0.00016, shadows=0.8, midtones=0.5, highlights=0.1, colour=0.30,
    sharpen=0.35,
)
# film stocks as Photoshop ships them
STOCK = "Kodak 5205 Fuji 3510 (by Adobe).cube"


def blur(a, sigma):
    """Gaussian through the spectrum, the edges mirrored."""
    if sigma <= 0:
        return a
    pad = int(sigma * 3) + 2
    h, w = a.shape[:2]
    pad = min(pad, h - 1, w - 1)
    b = np.pad(a, ((pad, pad), (pad, pad), (0, 0))[:a.ndim], mode="reflect")
    size = [next_fast_len(n, real=True) for n in b.shape[:2]]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (np.fft.fftfreq(size[0])[:, None] ** 2 + np.fft.rfftfreq(size[1])[None] ** 2)).astype(np.float32)
    f = rfft2(b, size, axes=(0, 1), workers=-1) * (g[..., None] if a.ndim == 3 else g)
    return irfft2(f, size, axes=(0, 1), workers=-1)[pad:pad + h, pad:pad + w].astype(np.float32)


def luminance(a):
    return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def smooth(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- lens
def lens(a, k, far):
    h, w = a.shape[:2]
    long = max(h, w)
    if k["corners"]:
        soft = blur(a, k["corners"] * long * 2)
        a = a + (soft - a) * (0.75 * smooth(far, 0.45, 1.05))[..., None]
    if k["fringe"]:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        cy, cx = (h - 1) / 2, (w - 1) / 2
        out = a.copy()
        for c, sign in ((0, 1), (2, -1)):
            s = 1 - sign * k["fringe"] * far ** 2 * 2                  # grows towards the corners, nothing in the middle
            out[..., c] = map_coordinates(a[..., c], ((y - cy) * s + cy, (x - cx) * s + cx), order=3, mode="nearest", prefilter=True)
        a = np.maximum(out, 0)
    return a * (1 - k["falloff"] * np.clip(far, 0, 1.1) ** 3)[..., None]


# ---------------------------------------------------------------- film
def scatter(a, k):
    long = max(a.shape[:2])
    if k["bloom"]:
        a = a * (1 - k["bloom"]) + k["bloom"] * (0.6 * blur(a, 0.0022 * long) + 0.4 * blur(a, 0.011 * long))
    if k["halation"]:
        hot = a * smooth(luminance(a), 0.35, 0.95)[..., None]
        back = luminance(blur(hot, 0.0016 * long))
        a = a + k["halation"] * back[..., None] * np.array([1.0, 0.32, 0.08], np.float32)
    return a


def neutral(c, start):
    """Khronos PBR Neutral: keeps the colours of a product, rolls the highlights off, here earlier than its 0.76."""
    low = c.min(-1, keepdims=True)
    c = c - np.where(low < 0.08, low - 6.25 * low * low, 0.04)
    peak = c.max(-1, keepdims=True)
    d = 1 - start
    new = 1 - d * d / (np.maximum(peak, start) + d - start)
    g = 1 - 1 / (0.15 * (peak - new) + 1)
    return np.where(peak < start, c, c * new / np.maximum(peak, 1e-6) * (1 - g) + new * g)


def encode(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055).astype(np.float32)


def cube(name):
    for folder in sorted(Path("/Applications").glob("Adobe Photoshop 20*/Presets/3DLUTs"), reverse=True):
        if (f := folder / name).exists():
            rows = [line.split() for line in f.read_text(errors="ignore").splitlines()]
            v = np.array([r for r in rows if len(r) == 3 and r[0][0] in "-.0123456789"], np.float32)
            n = round(len(v) ** (1 / 3))
            return v.reshape(n, n, n, 3)                                # blue, green, red
    print(f"without the film stock: {name} not found in Photoshop")


def through(lut, a):
    n = lut.shape[0]
    at = np.moveaxis(a[..., ::-1], -1, 0).reshape(3, -1) * (n - 1)
    return np.stack([map_coordinates(lut[..., c], at, order=1, mode="nearest") for c in range(3)], -1).reshape(a.shape).astype(np.float32)


def grain(a, k, rng):
    """Clumps of silver and dye: finer than a detail, stronger in the shadows, almost gone in the whites."""
    h, w = a.shape[:2]
    sigma = k["clump"] * max(h, w)

    def layer():
        n = blur(rng.standard_normal((h, w), np.float32), sigma) + 0.0
        n /= n.std()
        big = blur(rng.standard_normal((h, w), np.float32), sigma * 2.4)
        n = 0.92 * n + 0.39 * big / big.std()                          # clumps are not all the same size
        return n
    same, own = layer(), np.stack([layer() for _ in range(3)], -1)
    own[..., 2] *= 1.25                                                # the blue layer is the coarsest
    n = same[..., None] * np.sqrt(1 - k["colour"] ** 2) + own * k["colour"]
    light = luminance(a)
    much = np.interp(light, [0, 0.03, 0.22, 0.5, 0.8, 1], [0.30 * k["shadows"], 0.55 * k["shadows"], k["shadows"], k["midtones"], (k["midtones"] + k["highlights"]) / 2, k["highlights"]])
    return a + k["grain"] * n * much[..., None].astype(np.float32)


# ---------------------------------------------------------------- print
def develop(negative, k, lut, seed):
    a = np.maximum(negative, 0) * 2 ** k["exposure"]
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    far = np.hypot(x - (w - 1) / 2, y - (h - 1) / 2) / np.hypot(w / 2, h / 2)      # 0 in the middle, 1 in the corners
    a = encode(neutral(scatter(lens(a, k, far), k), k["shoulder"]))
    if k["presence"]:
        light = luminance(a)
        a = a + (k["presence"] * (light - blur(light, 0.012 * max(h, w))) * 4 * light * (1 - light))[..., None]
    if k["sharpen"]:                                                               # before the grain, which must stay soft
        light = luminance(a)
        a = a + (k["sharpen"] * np.clip(light - blur(light, 0.00028 * max(h, w)), -0.06, 0.06))[..., None]
    a = np.clip(a, 0, 1)
    if lut is not None and k["stock"]:
        # the stock colours the metal, the rubber and the dark; the saturated colours belong to the watch face and stay as designed
        much = k["stock"] * (1 - smooth(a.max(-1) - a.min(-1), 0.07, 0.26)) * (1 - 0.6 * smooth(luminance(a), 0.55, 0.9))
        a = a + much[..., None] * (through(lut, a) - a)
    a = k["black"] + a * (1 - k["black"])
    if k["grain"]:
        a = grain(a, k, np.random.default_rng(seed))
    return np.clip(a, 0, 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("negatives", nargs="+", type=Path)
    ap.add_argument("--to", type=Path, required=True)
    ap.add_argument("--set", nargs="*", default=[], metavar="NAME=VALUE")
    ap.add_argument("--stock", default=STOCK)
    args = ap.parse_args()
    k = LOOK | {n: float(v) for n, v in (s.split("=") for s in args.set)}
    if wrong := set(k) - set(LOOK):
        ap.error(f"no such setting: {', '.join(wrong)}")
    lut = cube(args.stock)
    srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    args.to.mkdir(parents=True, exist_ok=True)
    for f in args.negatives:
        with OpenEXR.File(str(f)) as x:
            ch = x.channels()
            a = next(ch[n].pixels for n in ("RGB", "RGBA") if n in ch)[..., :3].astype(np.float32)
        a = develop(a, k, lut, zlib.crc32(f.stem.encode()))                         # each picture its own grain, always the same
        out = args.to / f"{f.stem}.jpg"
        Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(out, quality=95, subsampling=0, icc_profile=srgb, dpi=(300, 300))
        print(out.name, f"{a.shape[1]} x {a.shape[0]}", f"{out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
