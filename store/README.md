# Pi-Clock — Connect IQ Store submission kit

Everything needed to publish on the Connect IQ Store
(https://apps.garmin.com/developer/ › Upload an App).

| file | use |
|------|-----|
| `../bin/Pi-Clock.iq` | app package (release build, all devices). Rebuild with the command below before uploading. |
| `screenshots-v3/` | **the store page**, from the studio mockups: five screenshots (1000 px, < 150 KB), hero (1440×720, < 2 MB), cover (500×500, < 300 KB) |
| `icon-500.png`, `hero-1440x720.png` | the first cover and hero (November 2026) |
| `screenshots/theme-*.png` | one screenshot per theme (Forerunner 245 simulator, 10:47:38 on 26 Nov) |
| `screenshots/order-*.png` | the four disc orders (Negative theme) |
| `screenshots/fenix3-negative.png` | fenix 3 rendering (14-colour palette) |
| `captures/` | raw CIQ simulator window captures (fenix 9 Pro Solar 51 mm, fenix 3) |
| `marketing/` | the same images at 2000 px and one for each theme, for communication |
| `screenshots-v2/` | the store screenshots of November 2026, from the simulator |
| `listing.md` | title, descriptions, What's New, category |

Rebuild the package:

```sh
cd ..
JAVA_HOME=/opt/homebrew/opt/openjdk monkeyc -e -r -f monkey.jungle \
  -y ~/.garmin/developer_key.der -o bin/Pi-Clock.iq
```

## Upload form (checked on the developer dashboard, Nov 2026)

Dashboard › Uploaded Apps › Get Started (`apps.garmin.com/developer/upload`).

**Step 1, Attach File**
- File Path: `bin/Pi-Clock.iq`
- App Version (max 20 chars): `1.0.0`. Keep it the same as `version` in `manifest.xml`.
- Beta App: leave unchecked for the public release. Check it to upload a private
  test build that never goes public.
- Submitting step 1 means you accept the Developer License Agreement and Terms of Use.

**Step 2, Enter Details** (appears once the `.iq` is validated):
- Title (≤ 50), Description (≤ 4000), What's New: from `listing.md`
- Hero image: `screenshots-v3/hero-1440x720.jpg`
- Category: Geek (it has no subcategories)
- Collects user data: No. ANT+: No. Regional limits: No.
- Cover image: `screenshots-v3/cover-500.jpg`. Device icons: No.
- Screen images: **5 at most**, each < 150 KB. Used: `screenshots-v3/1` to `5`, in this order.
- Email address: **public** contact for the listing. Garmin advises against a personal address.
- Review notification: Yes.
- App Migration: **No**. `monkey.jungle` picks the source path per device, so a
  device the store adds automatically would build without `PiClockApp`.
- Monetization: No for now. To sell, set up the Merchant Account first (below).

## Selling

- Dashboard › Merchant Account › Set Up Merchant Account. There is an annual
  non-refundable fee of 100 USD, plus a service fee on sales. Approval takes
  several days.
- Once approved, upload a new version with Monetization = Yes › Connect IQ
  Merchant Account, and pick a price.
- Trial mode isn't supported for watch faces.

**After submitting:** Garmin reviews it, usually within 72 h. While it's
pending you can preview and download the app yourself. If it's rejected, the
reasons come by email and you can re-upload.

**Account:** the developer name is set under Settings and shows on the
listing. The Trial App callback credentials are for trial apps, and watch
faces can't use trial mode.

## Before you submit

- [ ] `version` in `manifest.xml` (1.0.0 for the first release)
- [ ] Rebuild `bin/Pi-Clock.iq`
- [ ] Test on your own watch (sideload `.prg`, see the main README)
- [ ] Keep `~/.garmin/developer_key.der` backed up: every future update must be signed with it
- [ ] Decide on a support contact and a licence (none is set)
- [ ] The order screenshots were taken right after 08:00, when the minute pie is nearly empty; reshoot at a busier time if you want richer images

## Images

`tools/make_marketing.py` builds every image from `mockups/`; it adds the titles and the labels:

```
tools/mockup/series.sh store-front store-lineup store-themes store-orders      # only if the model or the light changed
uv run --with pillow python tools/make_marketing.py
```

- `marketing/`, 2000 px: 1 how to read it, 2 the five themes, 3 the disc orders, 4 to 8 one picture for each theme, the hero and the cover
- `screenshots-v3/`, for the store: 1 Paper, 2 how to read it, 3 the five themes, 4 macro, 5 the disc orders, the hero and the cover

The `store-` mockups show 2 April 2026, 10:08:40: every pie is still growing and ends at a different angle, so each dot of
"how to read it" sits on its own pie.

**Captures:** fenix 9 Pro Solar 51 mm simulator, using `pcrun.sh`.
- Mode `busy` is frozen at 26 Nov 10:47:38. The Black & White capture (`fenix9pro51-t4o0.png`, 2026-11-21) used the same frozen time: in a test copy, `PieFace.compute()` is patched after `sec = clk.sec;` with fixed f/lap values (f = 329.45/365, (10+47.63/60)/12, 47.63/60, 38/60; laps 0,0,0,1).
- Mode `read` is 2 Apr 10:08:40. Every pie is on a growing lap and ends at a different angle, so the dots in image 1 each sit on their own pie.

On the store's edit form, "Change" doesn't save a new screenshot. Delete the old one with its X, then add the new one with Add Images, one file at a time.

## Studio mockups (`mockups/`)

3D renders of a fenix 9 Pro Solar 51 mm in titanium, modelled in `tools/mockup/watch.py` (Blender 5.1, no outside model or
photo). The front follows Garmin's own device image, the sides follow photographs in reviews. The face is drawn by
`tools/mockup/face.py` with the rules and the 64 colours of the watch, at its 280 px. All show 14 July 2026, 02:35:52, except
`store-`, `negative-` and `ocean-`.

- Files: `THEME-SHOT.jpg`, 3200 x 4000. Themes: paper, mono, bw. Shots: front, three-quarter, profile, macro.
- `clasp.jpg`, 3200 x 4000: from behind, the buckle. The band follows Garmin's 26 mm QuickFit silicone band.
- The three themes together, landscape, 4200 x 2800: `trio.jpg` (one in front, two turned) and `lineup.jpg` (side by side, facing the camera).
- Each picture is also a Blender file in `mockups/blender/`: open it, press F12.
- `mockups/negatives/`: what Blender renders, linear EXR without any effect. `tools/mockup/develop.py` makes the prints from them.
- `lineup-4x5`, `bw-macro-9x16`, `paper-three-quarter-9x16`: the Instagram formats of 27 December 2026, from the model before its
  edges were softened. `watch.py` makes such formats with `--ratio`, `--zoom` and `--rise`.
- `mockups/fenix-3/`: the first series, on a fenix 3 with its 14 colours.

All of it again, or only some pictures (`WIDTH`, `SAMPLES` and `OUT` make a quick try elsewhere):

```
tools/mockup/series.sh
tools/mockup/series.sh lineup clasp
```

The same, step by step:

```
python3 tools/mockup/face.py Paper "2026-07-14 02:35:52" /tmp/face.png 32        # Paper, Mono or "B&W"; needs numpy and pillow
/Applications/Blender.app/Contents/MacOS/Blender -b --python tools/mockup/watch.py -- front /tmp/front.exr --face /tmp/face.png --width 3200 --samples 300 --save /tmp/front.blend
uv run tools/mockup/develop.py /tmp/front.exr --to /tmp
```

`trio` and `lineup` take three images after `--face`: centre, left, right. `check` is a flat front view, to lay over Garmin's image.
If Blender stops without saving, set `CYCLES_METAL_DISABLE_BINARY_ARCHIVES=1` before it: a fault of its shader cache on the Mac.

### Development

The look of medium format film, made by `develop.py` in the order of a camera. Every value is in `LOOK`, at the top of the file;
`--set grain=0.03 fringe=0` changes some for one run, 0 turns a step off.

1. Lens: chromatic aberration (`fringe`, about one pixel, only towards the corners), softer and darker corners.
2. Film: a little light that spreads (`bloom`) and comes back red (`halation`), highlights that roll off early (`shoulder`), so the
   bright metal keeps its shape.
3. Print: local contrast (`presence`), then the colours of a film stock (`stock`), Kodak 5205 printed on Fuji 3510, read from
   Photoshop. Saturated colours are left alone: they are the ones of the watch face. `--stock "FILE.cube"` takes another one.
4. Grain: clumps of about half a pixel, strong in the shadows, light in the midtones, almost none in the whites (0.8, 0.5, 0.1).
