#!/usr/bin/env python3
"""The store and communication images, from the studio mockups.

    tools/mockup/series.sh          # the mockups, if they changed
    uv run --with pillow python tools/make_marketing.py

Input:  store/mockups/*.jpg
Output: store/marketing/        2000 px, for communication, with the hero and the cover
        store/screenshots-v3/   for the Connect IQ store: five screenshots (1000 px, under 150 KB), hero 1440 x 720, cover 500 px
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "store")
STORE, MARKETING = os.path.join(ROOT, "screenshots-v3"), os.path.join(ROOT, "marketing")
FG, DIM = (240, 240, 240), (165, 165, 172)
S = 2       # text is drawn at twice the size


def font(size):
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Futura.ttc", size * S)


def mockup(name, box=None):
    """A mockup, or a square of it (left, top, side: shares of the width), at 2000 px."""
    im = Image.open(os.path.join(ROOT, "mockups", name + ".jpg")).convert("RGB")
    if box:
        x, y, side = (round(v * im.width) for v in box)
        im = im.crop((x, y, x + side, y + side))
    return im.resize((1000 * S, 1000 * S), Image.LANCZOS)


def text(d, x, y, words, size, colour, anchor="mm"):
    d.text((x * S, y * S), words, font=font(size), fill=colour, anchor=anchor)


def how_to_read():
    im = mockup("store-front")
    d = ImageDraw.Draw(im)
    text(d, 500, 90, "Four pies. One time.", 52, FG)
    # 2 April, 10:08:40: name, share of the circle, distance of the dot, degrees behind the tip, height of the label
    radius = 188
    for name, f, r, back, up in [("Date", 91.42 / 365, 0.885, 9, 0.45), ("Hour", (10 + 8.667 / 60) / 12, 0.655, 9, -0.55),
                                 ("Minute", 8.667 / 60, 0.427, 10, -0.55), ("Seconds", 40 / 60, 0.193, 22, 0.45)]:
        a = math.radians(f * 360 - back)
        x, y = 500 + r * radius * math.sin(a), 500 - r * radius * math.cos(a)
        side = 1 if math.sin(a) > 0 else -1
        lx, ly = 500 + side * 285, 500 + up * radius
        d.line([(x * S, y * S), ((lx - side * 30) * S, ly * S), (lx * S, ly * S)], fill=FG, width=2 * S, joint="curve")
        d.ellipse([(x - 6.5) * S, (y - 6.5) * S, (x + 6.5) * S, (y + 6.5) * S], fill=FG, outline=(0, 0, 0), width=5)
        text(d, lx + side * 11, ly, name, 34, FG, "lm" if side > 0 else "rm")
    return im


def group(name, title, labels, size):
    im = mockup(name)
    d = ImageDraw.Draw(im)
    text(d, 500, 90, title, 52, FG)
    for x, y, words in labels:
        text(d, x, y, words, size, DIM)
    return im


def themes():
    x, top, low = (205, 500, 795), 503, 896
    return group("store-themes", "Five themes", [
        (x[0], top, "Negative"), (x[1], top, "Paper"), (x[2], top, "Ocean"),
        (352, low, "Mono"), (648, low, "Black & White")], 26)


def orders():
    return group("store-orders", "Your disc order", [
        (318, 503, "Date · Hour · Min · Sec"), (682, 503, "Sec · Min · Hour · Date"),
        (318, 896, "Hour · Min · Sec · Date"), (682, 896, "Min · Hour · Sec · Date")], 24)


def beauty(name, box, theme):
    im = mockup(name, box)
    text(ImageDraw.Draw(im), 500, 945, theme, 26, DIM)
    return im


def save(im, name, size, limit):
    path = os.path.join(STORE, name)
    im = im.resize(size, Image.LANCZOS)
    for q in range(94, 60, -2):
        im.save(path, quality=q, optimize=True, subsampling=0)
        if os.path.getsize(path) <= limit:
            break
    else:
        raise SystemExit(f"{name}: over {limit} bytes")
    print(name, size, os.path.getsize(path), "quality", q)


def main():
    os.makedirs(STORE, exist_ok=True)
    os.makedirs(MARKETING, exist_ok=True)
    read, five, order = how_to_read(), themes(), orders()
    turned, macro = (0.09, 0.16, 0.84), (0, 0.06, 1)
    lineup = Image.open(os.path.join(ROOT, "mockups", "store-lineup.jpg")).convert("RGB")
    cover = mockup("store-front", (0.2, 0.2, 0.6))
    for name, im in [("1-how-to-read", read), ("2-themes", five), ("3-disc-order", order),
                     ("4-negative", beauty("negative-three-quarter", turned, "Negative")), ("5-paper", beauty("paper-three-quarter", turned, "Paper")),
                     ("6-ocean", beauty("ocean-profile", turned, "Ocean")), ("7-mono", mockup("mono-macro", macro)),
                     ("8-black-white", beauty("bw-front", (0.08, 0.205, 0.84), "Black & White")),
                     ("hero-1440x720", lineup.resize((1440, 720), Image.LANCZOS)), ("cover-500", cover.resize((500, 500), Image.LANCZOS))]:
        im.save(os.path.join(MARKETING, name + ".png"), optimize=True)
    for name, im in [("1-paper", mockup("paper-three-quarter", turned)), ("2-how-to-read", read), ("3-themes", five),
                     ("4-macro", mockup("mono-macro", macro)), ("5-disc-order", order)]:
        save(im, name + ".jpg", (1000, 1000), 148_000)
    save(lineup, "hero-1440x720.jpg", (1440, 720), 1_900_000)
    save(cover, "cover-500.jpg", (500, 500), 290_000)


if __name__ == "__main__":
    main()
