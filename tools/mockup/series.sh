#!/bin/zsh
# The whole series: faces, negatives, prints. Needs Blender, uv and Photoshop (for the film stock).
#   tools/mockup/series.sh                 all of it, about half an hour
#   tools/mockup/series.sh lineup clasp    only these
#   WIDTH=1000 SAMPLES=48 OUT=/tmp/try tools/mockup/series.sh lineup     a quick try, outside the project
set -e
cd "${0:A:h}/../.."
OUT=${OUT:-store/mockups} WIDTH=${WIDTH:-3200} SAMPLES=${SAMPLES:-300}
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
export CYCLES_METAL_DISABLE_BINARY_ARCHIVES=1       # Blender's shader cache can stop it before it saves
work=$(mktemp -d); trap 'rm -rf $work' EXIT
mkdir -p $OUT/negatives $OUT/blender
all=(store-{front,lineup,themes,orders} negative-three-quarter ocean-profile {paper,mono,bw}-{front,three-quarter,profile,macro} clasp trio lineup)
for t name in paper Paper mono Mono bw "B&W"; do uv run -q --with numpy --with pillow python tools/mockup/face.py $name "2026-07-14 02:35:52" $work/$t.png 32; done
# for the store: 10:08:40 on 2 April, every pie still growing; n1 n2 n3 are the other orders of the discs
for t name order in n Negative dhms p Paper dhms o Ocean dhms m Mono dhms b "B&W" dhms n1 Negative smhd n2 Negative hmsd n3 Negative mhsd; do
  uv run -q --with numpy --with pillow python tools/mockup/face.py $name "2026-04-02 10:08:40" $work/$t.png 32 $order
done
for shot in ${@:-$all}; do
  w=$WIDTH frame=()
  case $shot in
    trio|lineup) view=$shot; w=$((WIDTH * 21 / 16)); faces=($work/paper.png $work/mono.png $work/bw.png) ;;
    store-front) view=front; w=$((WIDTH * 3 / 4)); faces=($work/n.png); frame=(--ratio 1:1 --zoom 1.1) ;;
    store-lineup) view=lineup; faces=($work/n.png $work/p.png $work/o.png); frame=(--ratio 2:1 --zoom 0.92) ;;
    store-themes) view=themes; w=$((WIDTH * 3 / 4)); faces=($work/{n,p,o,m,b}.png); frame=(--ratio 1:1) ;;
    store-orders) view=orders; w=$((WIDTH * 3 / 4)); faces=($work/{n,n1,n2,n3}.png); frame=(--ratio 1:1) ;;
    negative-*) view=${shot#*-}; faces=($work/n.png) ;;
    ocean-*) view=${shot#*-}; faces=($work/o.png) ;;
    clasp) view=clasp; faces=($work/mono.png) ;;
    *) view=${shot#*-}; faces=($work/${shot%%-*}.png) ;;
  esac
  $BLENDER -b --python-exit-code 1 --python tools/mockup/watch.py -- $view $OUT/negatives/$shot.exr --face $faces --width $w --samples $SAMPLES $frame --save $OUT/blender/$shot.blend > $work/log 2>&1 || { tail -20 $work/log; exit 1; }
  uv run -q tools/mockup/develop.py $OUT/negatives/$shot.exr --to $OUT
done
