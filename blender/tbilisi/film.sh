#!/bin/bash
# One machine of the render workflow: film.sh <part> <minutes>. Renders its share in stages, develops each stage and keeps it in the release:
# <stage>-<part>.tar (as rendered) and <stage>-<part>-dev.tar (developed; only for the film: the places to walk to are joined from several machines, by stands_pack.py). A stage that is there already is left out, so a second run goes on where the first one stopped.
set -o pipefail; P=$1; END=$(( $(date +%s) + $2 * 60 )); B=blender/tbilisi; long=0; R=$GITHUB_REPOSITORY
DEV=$(grep -q film.json $B/now.json && echo 1); python3 $B/parts.py "$P" work/stages; have=$(gh release view "$TAG" -R "$R" --json assets --jq '.assets[]|select(.state=="uploaded")|.name')
up() { for n in 1 2 3 4 5; do gh release upload "$TAG" "$@" -R "$R" --clobber && return 0; sleep $((n * 10)); done; return 1; }
for f in work/stages/*.json; do
  s=$(basename "$f" .json); [ "$(cat "$f")" = "[]" ] && continue; echo "$have" | grep -qxE "$s-$P(-dev)?.tar" && { [ -z "$DEV" ] || echo "$have" | grep -qx "$s-$P-dev.tar"; } && { echo "$s is there"; continue; }
  t=$(date +%s); [ $((t + long * 11 / 10)) -gt $END ] && { echo "no time left for $s"; exit 1; }
  rm -rf work/out work/dev; python3 $B/shoot.py work/scene.blend "$f" work/out | grep --line-buffered -E "^[a-z][^ ]* [0-9]+s|rror|open|film:"
  rm -f work/out/*.part*; [ "$(ls work/out/*.exr | wc -l)" = "$(python3 -c "import json,sys;print(len(json.load(open(sys.argv[1]))))" "$f")" ] || { echo "$s is not complete"; exit 1; }
  [ -z "$DEV" ] && { tar cf "work/$s-$P.tar" -C work/out . && ls -la work/*.tar && up "work/$s-$P.tar" || exit 1; rm -f work/*.tar; n=$(( $(date +%s) - t )); [ $n -gt $long ] && long=$n; echo "$s: $((n / 60)) minutes"; continue; }
  python3 $B/pack.py develop work/out work/dev || exit 1
  tar cf "work/$s-$P.tar" -C work/out . && tar cf "work/$s-$P-dev.tar" -C work/dev . && ls -la work/*.tar && up "work/$s-$P.tar" && up "work/$s-$P-dev.tar" || exit 1
  rm -f work/*.tar; n=$(( $(date +%s) - t )); [ $n -gt $long ] && long=$n; echo "$s: $((n / 60)) minutes"
done
