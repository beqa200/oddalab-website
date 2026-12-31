#!/bin/bash
# From nothing to the pictures of the page, on one machine. Every step can be stopped and started again: finished files are kept.
# Needs about 16 GB of memory. At full size the film takes about 40 hours on four processor cores, so the pictures of the page are
# rendered by .github/workflows/film.yml on twenty machines at once (push the branch claude/film-render), or on a graphics card.
# After that workflow, unpack the parts of its draft release into out/ and start with the step "develop".
set -e; cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3.13 -m venv .venv; .venv/bin/pip install bpy==5.3.1 numpy scipy numba pillow opencv-python-headless opencolorio OpenEXR; fi   # bpy asks for the Python version it was built for
P=.venv/bin/python; SITE=../site/public/film; export ASSETS=$PWD/assets FILM=$PWD; export OCIO=${OCIO:-$($P -c 'import bpy, os; print(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles/colormanagement/config.ocio"))')}; mkdir -p gen out tex assets
[ -f assets/hdri/belfast_8k.exr ] || $P src/assets.py      # skies, materials and plants (Poly Haven, CC0)
[ -f tex/travertine_d.jpg ] || $P src/textures.py tex                      # travertine, limewash, cloth, water: made here
[ -f gen/complex.blend ] || $P src/build_complex.py gen/complex.blend      # the towers, the court, the river, the city, the apartment
[ -f gen/panes.json ] || $P src/panes.py gen/complex.blend gen/panes.json  # where the glass is, for the depth maps
for k in $($P src/parts.py film.json | sed -n 's/^parts=//p' | tr -d '[]",'); do $P src/parts.py film.json $k gen/$k.json; $P src/cine.py gen/complex.blend gen/$k.json out; done
$P src/film_pack.py develop out gen/film film.json                         # develop: the light and the colour of every picture
$P src/film_pack.py depth out gen/depth; for k in wide tall; do $P src/motion.py gen/complex.blend gen/depth film.json gen/moves $k; done   # which way every board flies between two pictures
$P src/film_pack.py encode gen/film $SITE film.json gen/moves; $P src/film_pack.py stills out $SITE
$P src/walk_pack.py out $SITE/places gen/panes.json; $P src/floor_marks.py ../site/src/home/floors.json
