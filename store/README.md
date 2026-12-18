# Pi-Clock — Connect IQ Store submission kit

Everything needed to publish on the Connect IQ Store
(https://apps.garmin.com/developer/ › Upload an App).

| file | use |
|------|-----|
| `../bin/Pi-Clock.iq` | app package (release build, all devices). Rebuild with the command below before uploading. |
| `icon-500.png` | store cover image (500×500, < 300 KB) |
| `hero-1440x720.png` | optional hero image for the mobile store (1440×720, < 2 MB) |
| `screenshots/theme-*.png` | one screenshot per theme (Forerunner 245 simulator, 10:47:38 on 26 Nov) |
| `screenshots/order-*.png` | the four disc orders (Negative theme) |
| `screenshots/fenix3-negative.png` | fenix 3 rendering (14-colour palette) |
| `captures/` | raw CIQ simulator window captures (fenix 9 Pro Solar 51 mm, fenix 3) |
| `marketing/` | 2000 px step images + hero + cover, for communication |
| `screenshots-v2/` | the same five steps at 1000 px, < 150 KB: **the store screenshots** |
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
- Hero image: `hero-1440x720.png`
- Category: Geek (it has no subcategories)
- Collects user data: No. ANT+: No. Regional limits: No.
- Cover image: `icon-500.png`. Device icons: No.
- Screen images: **5 at most**, each < 150 KB. Used: theme-1..4 and order-2.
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

`tools/make_marketing.py` builds every image from `captures/`:
- `marketing/`: 2000 px images for communication
  - 1 how to read it
  - 2 themes (all five, 3 + 2 grid)
  - 3 disc order
  - 4–7 beauty shots: Negative, Paper, Ocean, Mono
  - also the hero (1440×720) and the cover (500 px)
- `screenshots-v2/`: the same seven at 1000 px, under 150 KB each. The store takes 5 at most.

**Captures:** fenix 9 Pro Solar 51 mm simulator, using `pcrun.sh`.
- Mode `busy` is frozen at 26 Nov 10:47:38. The Black & White capture (`fenix9pro51-t4o0.png`, 2026-11-21) used the same frozen time: in a test copy, `PieFace.compute()` is patched after `sec = clk.sec;` with fixed f/lap values (f = 329.45/365, (10+47.63/60)/12, 47.63/60, 38/60; laps 0,0,0,1).
- Mode `read` is 2 Apr 10:08:40. Every pie is on a growing lap and ends at a different angle, so the dots in image 1 each sit on their own pie.

On the store's edit form, "Change" doesn't save a new screenshot. Delete the old one with its X, then add the new one with Add Images, one file at a time.
