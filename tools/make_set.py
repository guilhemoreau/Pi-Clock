#!/usr/bin/env python3
"""Write a Connect IQ settings file (.SET) for a sideloaded Pi-Clock.

Sideloaded faces get no settings from the Garmin Connect app. The watch keeps
an app's settings in GARMIN/APPS/SETTINGS/<PRG name>.SET, in the same format
the simulator writes (magic ABCDABCD + key strings, DA7ADA7A + a dictionary).

usage: make_set.py THEME ORDER [LIVESEC] [-o PICLOCK.SET]
  THEME 0 Negative, 1 Paper, 2 Ocean, 3 Mono, 4 Black & White
  ORDER 0 D-H-M-S, 1 S-M-H-D, 2 H-M-S-D, 3 M-H-S-D
  LIVESEC 1/0 (default 1; ignored on the fenix 3)
"""
import argparse, struct

p = argparse.ArgumentParser()
p.add_argument("theme", type=int, choices=range(5))
p.add_argument("order", type=int, choices=range(4))
p.add_argument("live", type=int, nargs="?", default=1, choices=(0, 1))
p.add_argument("-o", default="PICLOCK.SET")
a = p.parse_args()

keys = b""
offs = {}
for k in ("theme", "liveSec", "order"):           # same layout as the simulator
    offs[k] = len(keys)
    keys += struct.pack(">H", len(k) + 1) + k.encode() + b"\0"
strs = struct.pack(">II", 0xABCDABCD, len(keys)) + keys

STR, NUM, BOOL, DICT = 3, 1, 9, 11
body = struct.pack(">BI", DICT, 3)
body += struct.pack(">BI", STR, offs["theme"]) + struct.pack(">Bi", NUM, a.theme)
body += struct.pack(">BI", STR, offs["liveSec"]) + struct.pack(">BB", BOOL, a.live)
body += struct.pack(">BI", STR, offs["order"]) + struct.pack(">Bi", NUM, a.order)
data = struct.pack(">II", 0xDA7ADA7A, len(body)) + body

open(a.o, "wb").write(strs + data)
print("wrote", a.o, "theme", a.theme, "order", a.order, "liveSec", a.live)
