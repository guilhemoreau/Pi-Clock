"""Build the store / communication images from simulator captures.

Input:  store/captures/*.png  (CIQ simulator window captures, see store/README.md)
Output: store/marketing/*.png       2000 px, for communication
        store/screenshots-v2/*      1000 px, < 150 KB, for the Connect IQ store
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), '..', 'store')
CAP = os.path.join(ROOT, 'captures')
BG_EDGE = (8, 8, 10)
BG_GLOW = (34, 34, 40)
FG = (240, 240, 240)
DIM = (130, 130, 138)

# watch screen inside a fenix 9 Pro 51 mm capture (x0, y0, x1, y1)
F9_SCREEN = (145, 317, 702, 874)
# pie radius fractions per rank (PieFace.configure)
FR = [1.0, 0.7706, 0.5413, 0.3119]


def font(size):
    for p in ['/System/Library/Fonts/Supplemental/Futura.ttc',
              '/System/Library/Fonts/Helvetica.ttc']:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def background(W, H, glow=None):
    """Near-black with a soft radial glow (centre x, y, radius)."""
    gx, gy, gr = glow or (W / 2, H / 2, max(W, H) * 0.55)
    small = Image.new('RGB', (W // 8, H // 8))
    px = small.load()
    for y in range(small.height):
        for x in range(small.width):
            t = min(1.0, math.hypot(x * 8 - gx, y * 8 - gy) / gr)
            t = t * t * (3 - 2 * t)
            px[x, y] = tuple(round(BG_GLOW[i] * (1 - t) + BG_EDGE[i] * t) for i in range(3))
    return small.resize((W, H), Image.BICUBIC)


def watch(name, crop=(3, 60, None, 1150)):
    """Simulator capture -> watch with a clean alpha matte."""
    im = Image.open(os.path.join(CAP, name)).convert('RGB')
    x1 = crop[2] or im.width - 3
    y1 = min(crop[3], im.height - 64)
    im = im.crop((crop[0], crop[1], x1, y1))
    key = im.copy()
    for c in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
        ImageDraw.floodfill(key, c, (255, 0, 255), thresh=60)
    mask = Image.new('L', im.size, 0)
    kp, mp = key.load(), mask.load()
    for y in range(im.height):
        for x in range(im.width):
            mp[x, y] = 0 if kp[x, y] == (255, 0, 255) else 255
    # eat the light fringe left by the white window, then soften the edge
    mask = mask.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    out = im.convert('RGBA')
    out.putalpha(mask)
    bb = mask.getbbox()
    w = out.crop(bb)
    w.offset = (crop[0] + bb[0], crop[1] + bb[1])
    return w


def fit(im, h):
    out = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    out.scale = h / im.height
    out.offset = getattr(im, 'offset', (0, 0))
    return out


def place(canvas, w, x, y):
    """Paste a watch with a soft contact shadow."""
    a = w.split()[3]
    sh = Image.new('L', (w.width + 200, w.height + 200), 0)
    sh.paste(a, (100, 100))
    sh = sh.filter(ImageFilter.GaussianBlur(max(8, w.height // 40)))
    sh = sh.point(lambda v: v * 0.75)
    black = Image.new('RGB', sh.size, (0, 0, 0))
    canvas.paste(black, (x - 100, y - 100 + w.height // 45), sh)
    canvas.paste(w, (x, y), w)


def centred(d, txt, y, f, col, W):
    d.text(((W - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=col)


def titled(title, W=2000, H=2000):
    im = background(W, H, (W / 2, H * 0.56, W * 0.62))
    d = ImageDraw.Draw(im)
    centred(d, title, 110, font(104), FG, W)
    return im, d


# 1 -- how to read it: each dot sits just inside the leading edge of its pie.
# Capture "read": 2 Apr 10:08:40, every pie on a growing lap.
# label heights, in screen radii from the centre (date, hour, minute, seconds)
LABEL_DY = [0.45, -0.55, -0.55, 0.45]
READ_F = [91.42 / 365.0, (10 + 8.667 / 60) / 12, 8.667 / 60, 40 / 60]


def step_read():
    im, d = titled('Four pies. One time.')
    w = watch('fenix9pro51-read.png')
    h = 1420
    wf = fit(w, h)
    x0 = (im.width - wf.width) // 2
    y0 = 380
    place(im, wf, x0, y0)
    s = wf.scale
    ox, oy = w.offset
    cx = x0 + ((F9_SCREEN[0] + F9_SCREEN[2]) / 2 - ox) * s
    cy = y0 + ((F9_SCREEN[1] + F9_SCREEN[3]) / 2 - oy) * s
    R = (F9_SCREEN[2] - F9_SCREEN[0]) / 2 * s
    # rank i band runs from FR[i+1] to FR[i]; order 0: date, hour, minute, seconds
    mids = [(FR[0] + FR[1]) / 2, (FR[1] + FR[2]) / 2, (FR[2] + FR[3]) / 2, FR[3] * 0.62]
    back = [9, 9, 10, 22]  # degrees behind the tip
    names = ['Date', 'Hour', 'Minute', 'Seconds']
    f = font(68)
    for k in range(4):
        a = math.radians(READ_F[k] * 360 - back[k])
        px = cx + mids[k] * R * math.sin(a)
        py = cy - mids[k] * R * math.cos(a)
        right = math.sin(a) > 0
        lx = x0 + wf.width + 30 if right else x0 - 30
        ly = cy + LABEL_DY[k] * R
        tw = d.textlength(names[k], font=f)
        ex = lx - 60 if right else lx + 60
        d.line([(px, py), (ex, ly), (lx, ly)], fill=FG, width=4, joint='curve')
        d.ellipse((px - 13, py - 13, px + 13, py + 13), fill=FG, outline=(0, 0, 0), width=5)
        tx = lx + 22 if right else lx - 22 - tw
        d.text((tx, ly - 44), names[k], font=f, fill=FG)
    return im


def grid(title, items, labels, lsize=52, h=700, per_row=2, gap_x=120, gap_y=150):
    """Watches in rows of per_row, each row centred (a short last row too)."""
    im, d = titled(title)
    ws = [fit(watch(n), h) for n in items]
    cw = ws[0].width
    f = font(lsize)
    for i, w in enumerate(ws):
        row, col = divmod(i, per_row)
        n = min(per_row, len(ws) - row * per_row)
        x0 = (im.width - n * cw - (n - 1) * gap_x) // 2
        x = x0 + col * (cw + gap_x)
        y = 330 + row * (h + gap_y)
        place(im, w, x, y)
        centred_x = x + w.width / 2
        d.text((centred_x - d.textlength(labels[i], font=f) / 2, y + h + 22), labels[i], font=f, fill=DIM)
    return im


def step_themes():
    return grid('Five themes',
                ['fenix9pro51-t0o0.png', 'fenix9pro51-t1o0.png', 'fenix9pro51-t2o0.png',
                 'fenix9pro51-t3o0.png', 'fenix9pro51-t4o0.png'],
                ['Negative', 'Paper', 'Ocean', 'Mono', 'Black & White'],
                h=640, per_row=3, gap_x=100, gap_y=160)


def step_orders():
    return grid('Your disc order',
                ['fenix9pro51-t0o0.png', 'fenix9pro51-t0o1.png', 'fenix9pro51-t0o2.png', 'fenix9pro51-t0o3.png'],
                ['Date · Hour · Min · Sec', 'Sec · Min · Hour · Date', 'Hour · Min · Sec · Date', 'Min · Hour · Sec · Date'],
                44)


def beauty(capture, name):
    W = H = 2000
    im = background(W, H, (W / 2, H * 0.47, W * 0.6))
    d = ImageDraw.Draw(im)
    w = fit(watch(capture), 1700)
    place(im, w, (W - w.width) // 2, 90)
    centred(d, name, 1860, font(56), DIM, W)
    return im


def hero():
    W, H = 1440, 720
    im = background(W, H, (1030, 360, 760))
    d = ImageDraw.Draw(im)
    d.text((90, 210), 'Pi-Clock', font=font(130), fill=FG)
    d.text((95, 380), 'Time in four pies.', font=font(50), fill=DIM)
    d.text((95, 445), 'No digits, no hands.', font=font(50), fill=DIM)
    ws = [fit(watch(n), 540) for n in ['fenix9pro51-t1o0.png', 'fenix9pro51-t0o1.png', 'fenix9pro51-t2o0.png']]
    x = 615
    # back to front: outer ones first, the middle one on top
    for i in (0, 2, 1):
        place(im, ws[i], x + i * 190, 80 if i % 2 == 0 else 120)
    return im


def cover():
    im = background(500, 500, (250, 240, 300))
    w = fit(watch('fenix9pro51-t0o1.png'), 470)
    place(im, w, (500 - w.width) // 2, 15)
    return im


def save_store(im, path, limit=150_000):
    small = im.resize((1000, 1000), Image.LANCZOS).convert('RGB')
    for q in (90, 85, 80, 75):
        small.save(path, quality=q, optimize=True)
        if os.path.getsize(path) <= limit:
            break
    return path, os.path.getsize(path)


def main():
    mk = os.path.join(ROOT, 'marketing')
    st = os.path.join(ROOT, 'screenshots-v2')
    for dname in (mk, st):
        os.makedirs(dname, exist_ok=True)
        for f in os.listdir(dname):
            os.remove(os.path.join(dname, f))
    images = [('1-how-to-read', step_read), ('2-themes', step_themes), ('3-disc-order', step_orders),
              ('4-negative', lambda: beauty('fenix9pro51-t0o2.png', 'Negative')),
              ('5-paper', lambda: beauty('fenix9pro51-t1o3.png', 'Paper')),
              ('6-ocean', lambda: beauty('fenix9pro51-t2o1.png', 'Ocean')),
              ('7-mono', lambda: beauty('fenix9pro51-t3o1.png', 'Mono'))]
    for name, fn in images:
        im = fn()
        im.save(os.path.join(mk, name + '.png'), optimize=True)
        p, n = save_store(im, os.path.join(st, name + '.jpg'))
        print(os.path.basename(p), n)
    h = hero()
    h.save(os.path.join(mk, 'hero-1440x720.png'), optimize=True)
    cover().save(os.path.join(mk, 'cover-500.png'), optimize=True)
    print('hero', os.path.getsize(os.path.join(mk, 'hero-1440x720.png')))


if __name__ == '__main__':
    main()
