#!/bin/bash
# The draft that opens with the film (site/film.html): what it needs besides the pictures that run.sh makes. Finished pictures are kept.
# On four processor cores: the rooms 25 minutes, the flight 35, the clouds 25.
set -e; cd "$(dirname "$0")"; P=.venv/bin/python; SITE=../site/public/film; D=$SITE/draft; mkdir -p draft out/draft
[ -f draft/room_wide.json ] || $P src/draft_room.py gen draft                                              # the living room in raw concrete, and finished but empty
[ -f draft/air_wide.json ] || $P src/draft_path.py gen draft .09                                           # the flight over the city, down to the pond
[ -f gen/valley.blend ] || $P src/draft_valley.py gen/scene.blend gen/valley.blend                         # the hillside and the city round the house
[ -f draft/noise128.bin ] || $P src/cloud_noise.py draft
for k in wide tall; do
  $P src/render.py gen/scene.blend draft/room_$k.json out/draft/room_$k stage=room spp=8 noise=.01
  $P src/render.py gen/valley.blend draft/air_$k.json out/draft/air_$k spp=8 noise=.015
  [ $k = wide ] && dw=(400 440 1.5) || dw=(288 324 1.4)
  $P src/encode.py out/draft/room_$k draft/room_$k.json $D/$k/room q=54 dw=${dw[0]} panes=gen/panes.json keep=1
  $P src/encode.py out/draft/air_$k draft/air_$k.json $D/$k/air q=54 dw=${dw[1]} panes=gen/panes.json keep=1
  (cd ../site; node tools/clouds.mjs ../blender/draft/noise128.bin ../blender/out/draft/clouds_$k $k .8; node tools/clouds.mjs ../blender/draft/noise128.bin ../blender/out/draft/first_$k $k ${dw[2]} 0,0,1)
  $P src/cloud_pack.py out/draft/clouds_$k $D/$k/sky out/draft/first_$k/00.png
  $P src/draft_film.py $k $SITE $D/$k draft/room_$k.json                                                 # one film out of the flight, the walk that is there already, and the room
done
S=$D/still; mkdir -p $S                                                                              # the single pictures, for the page standing still
$P src/stills.py $S out/draft/air_wide draft/air_wide.json land=kair024; $P src/stills.py $S out/draft/room_wide draft/room_wide.json balcony=kraw046,raw=kraw066,bare=kbare069
$P src/stills.py $S out/draft/air_tall draft/air_tall.json land=kair024 -m; $P src/stills.py $S out/draft/room_tall draft/room_tall.json balcony=kraw038,raw=kraw050,bare=kbare051 -m
$P -c "from PIL import Image; [Image.open(f'out/draft/first_{k}/00.png').convert('RGB').save(f'$S/clouds{m}.jpg', quality=82, optimize=True, progressive=True) for k, m in (('wide', ''), ('tall', '-m'))]"
(cd ../site; node tools/floors.mjs)                                                                        # the outlines of the floors in the floor selector
