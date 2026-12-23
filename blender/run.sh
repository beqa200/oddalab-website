#!/bin/bash
# From nothing to the pictures of the page. Every step can be stopped and started again: finished files are kept.
# Needs about 16 GB of memory. On four processor cores the renders take about seven hours; a graphics card is many times faster.
set -e; cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; .venv/bin/pip install bpy numpy scipy pillow opencv-python-headless opencolorio OpenEXR; fi   # bpy asks for the Python version it was built for
P=.venv/bin/python; SITE=../site/public/film; mkdir -p gen out tex
$P src/assets.py                                                           # skies, materials and plants (Poly Haven, CC0)
[ -f tex/travertine_d.jpg ] || $P src/textures.py tex                      # travertine, limewash, cloth, water: made here
[ -f gen/scene.blend ] || $P src/build.py gen/scene.blend                  # the house, the apartment, the garden
[ -f gen/wide.json ] || { $P src/path.py gen/wide.json wide; $P src/turn.py gen/wide.json 12; $P src/between.py gen/wide.json 6; }   # the walk, for screens wider than high
[ -f gen/tall.json ] || { $P src/path.py gen/tall.json tall .1; $P src/between.py gen/tall.json 6; }              # and for upright ones
[ -f gen/panes.json ] || $P src/panes.py gen/scene.blend gen/panes.json      # where the glass is, for the depth maps
[ -f gen/places.json ] || $P src/places.py gen/places.json gen/day.json gen/evening.json   # where a visitor can walk by himself
for s in wide:wide tall:tall day:places evening:places; do $P src/render.py gen/scene.blend gen/${s%:*}.json out/${s#*:} noise=.01 spp=8; done
for s in wide:400 tall:288; do rm -rf $SITE/${s%:*}; $P src/encode.py out/${s%:*} gen/${s%:*}.json $SITE/${s%:*} q=54 dw=${s#*:} panes=gen/panes.json; done
$P src/rooms.py out/places gen/places.json $SITE/places gen/day.json,gen/evening.json q=60
$P src/stills.py $SITE/still out/wide gen/wide.json hero=k000,pond=k012,floors=k023,living=k066,kitchen=k078,bedroom=k096,terrace=k114,garden=k128,end=k151
$P src/stills.py $SITE/still out/tall gen/tall.json hero=k000,pond=k008,floors=k017,living=k048,kitchen=k058,bedroom=k068,terrace=k085,garden=k095,end=k112 -m
