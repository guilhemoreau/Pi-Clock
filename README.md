# Pi-Clock — Garmin Connect IQ watch face

An abstract watch face for Garmin watches. No digits, no hands: four solid
pies read the time by how far they have swept.

![Pi-Clock themes: Negative, Paper, Ocean, Mono](docs/themes.png)

## How to read it

Four pies are drawn from the centre, stacked by size. Each one sweeps
clockwise from 12, and how far it has swept is its value:

| pie     | value                          |
|---------|--------------------------------|
| date    | day of the year / days in year |
| hour    | 12 h                           |
| minute  | 60 min                         |
| seconds | 60 s                           |

**No snap at the loop point:** laps alternate, so a pie never jumps back to
empty. On one lap it grows from 12. On the next lap it starts full, and its
tail erases it from 12, so you read the value at the trailing edge. The lap
is set by the next unit up:
- seconds by the minute
- minute by the hour
- hour by the half-day (it grows in the morning and erases in the afternoon)
- date by the year

**Negative overlaps:** where pies overlap, each pie inverts what it sweeps
over. The colour of every combination is the background XOR the colours of
the covering pies, snapped to the watch palette. If that colour would equal
a combination one pie away, the next-nearest colour is used, so every pie
edge stays visible.

## Settings

| setting      | options | where |
|--------------|---------|-------|
| Theme        | Negative, Paper, Ocean, Mono, Black & White | Garmin Connect app; on the watch on CIQ 3.2+ |
| Disc order   | outer → centre: Date-Hour-Min-Sec, Sec-Min-Hour-Date, Hour-Min-Sec-Date, Min-Hour-Sec-Date | same |
| Live seconds | on (default) / off: keep the seconds pie running while the watch sleeps | CIQ 3.2+ watches |

On the watch: long-press MENU › Watch Face › Pi-Clock › Customize.

## Devices and seconds

| path | devices | seconds while asleep |
|------|---------|----------------------|
| `source/legacy` | fenix 3, fenix 3 HR, D2 Bravo (Titanium): CIQ 1.x, 14 colours | Freeze at the last awake position, jump to the current second on wake. These watches have no partial updates and no timers in sleep. |
| `source/mip` + `source/mip64` | MIP watches with CIQ 3.2+, 64 colours: fenix 5 Plus/6/7, fenix 8 Solar, fenix 9 Pro Solar, Enduro, FR 245/255/645 M/745/945/955, MARQ, Descent Mk2, vívoactive 3 M/4, Legacy series | Live. See below. |
| `source/mip` + `source/mip2` | Black & white MIP watches with a subscreen: Instinct 2/2S/2X, Instinct 3 Solar 45 mm, Instinct E 40/45 mm, Instinct Crossover, Descent G1 | Live. |

`monkey.jungle` picks the path for each device. The pie engine
(`source/common/PieFace.mc`) is shared, and the radii scale to each screen
(156–280 px).

**Black & white watches:** two colours, so every theme becomes pure XOR
(each pie edge flips black/white; Paper is black on white) and
anti-aliasing is off (`Mix.SMOOTH`). The smallest disc, whichever value
the disc order puts in the centre, is drawn alone in the subscreen circle
(`WatchUi.getSubscreen`); the main dial keeps the three larger discs.

**Live seconds in low power (mip):**
- **What the watch allows:** asleep, it redraws the full face once a
  minute. In between it calls `onPartialUpdate` every second, under a tight
  power budget.
- **Why this is cheap:** each second only one slice changes, the part of
  the seconds pie's bands between the last second and the new one.
  `PieFace.drawSecondsSlice` repaints just that slice, in its final colours,
  clipped (`setClip`) to its bounding box. That's a few hundred pixels, with
  no off-screen buffer.
- **Fallback:** if the watch reports the budget exceeded
  (`onPowerBudgetExceeded`), or the user turns Live seconds off, the
  seconds pie freezes during sleep as on the fenix 3.

**AMOLED watches are not supported:** they allow no seconds in always-on
mode, and full-colour pies break the burn-in rules.

## Themes

The theme colours live in `tools/gen_themes.py`. It generates
`source/legacy/Mix.mc` (14 colours), `source/mip64/Mix.mc` (64 colours) and
`source/mip2/Mix.mc` (black & white), and checks that every pie edge is visible. To add or change a theme:
1. Edit `THEMES` in `tools/gen_themes.py`.
2. Run `python3 tools/gen_themes.py`.
3. Add the theme's name to `resources/strings/strings.xml`.
4. Add it to the theme lists in both `settings.xml` files and in
   `source/mip/SettingsMenu.mc`.

`tools/make_icons.py` redraws the launcher icon and `store/icon-500.png`.

## Build

```sh
export JAVA_HOME=/opt/homebrew/opt/openjdk
# one device, for the simulator or sideloading
monkeyc -f monkey.jungle -d fenix3 -y ~/.garmin/developer_key.der -o bin/PiClock-fenix3.prg
monkeydo bin/PiClock-fenix3.prg fenix3
# store package, all devices (release build)
monkeyc -e -r -f monkey.jungle -y ~/.garmin/developer_key.der -o bin/Pi-Clock.iq
```

Sideload on a fenix 3: `cp bin/PiClock-fenix3.prg /Volumes/GARMIN/GARMIN/APPS/PICLOCK.PRG`,
eject, then pick Pi-Clock under Watch Face.

### Settings on a sideloaded watch

The Garmin Connect app only offers settings for store installs. To try
settings on a sideloaded watch, write the settings file yourself. The
watch keeps them in `GARMIN/APPS/SETTINGS/<PRG name>.SET`:

```sh
python3 tools/make_set.py 2 1 -o /Volumes/GARMIN/GARMIN/APPS/SETTINGS/PICLOCK.SET   # Ocean, Sec-Min-Hour-Date
```

The file is byte-identical to the one the simulator writes. To check
settings in the simulator without the watch, use File › Edit Persistent
Storage › Edit Application.Properties data while the face runs. That edits
the same properties the phone app would.

## Publishing

See [`store/README.md`](store/README.md). Sign every update with the same
developer key (`~/.garmin/developer_key.der`); the store refuses updates
signed with a different key. Bump `version` in `manifest.xml` for each
release.

## Credits

Thanks to the Connect IQ creators and to the Garmin developer community,
whose open-source watch faces, samples and forum answers make faces like
this one possible.
