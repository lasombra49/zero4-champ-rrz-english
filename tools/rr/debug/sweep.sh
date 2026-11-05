#!/bin/sh
# Overflow sweep: every scene in tools/debug/scenes.json, warped from the hub with A-mash and the overflow probe.
#   sh tools/debug/sweep.sh [FRAMES]    (after python3 tools/debug/warp.py regen); then
#   python3 -X utf8 tools/overflow.py work/qa/sweep_*/log.txt
cd "$(dirname "$0")/../.." || exit 1
frames=${1:-6000}
for s in $(python3 -c "import json;print(' '.join(k for k in json.load(open('tools/debug/scenes.json')) if not k.startswith('_')))"); do
  python3 -X utf8 tools/debug/warp.py "$s" --frames "$frames" --out "work/qa/sweep_$s" \
    --script tools/lua/overflow.lua > /dev/null 2>&1
  echo "$s: $(grep -c OVERFLOW "work/qa/sweep_$s/log.txt" 2>/dev/null)"
done
