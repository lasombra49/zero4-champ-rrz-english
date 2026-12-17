#!/bin/sh
# usage: run_batch.sh NN  -> both ROMs for work/pp/batch_NN, probes in work/pp/vmstale.lua
cd /home/claude/zero4-champ-rrz-english
export TRANSLATE_SKILL=/home/claude/ext/translate-retro-game/skills/translate-retro-game
export MESEN=$PWD/tools/mesen/Mesen
ONLY=$(paste -sd, work/pp/batch_$1)
python3 -X utf8 tools/debug/warp.py sweep --only "$ONLY" --rom build/zero4rrz_en.sfc --tag pp_en --script work/pp/vmstale.lua --jobs 2 > work/pp/en_$1.log 2>&1
python3 -X utf8 tools/debug/warp.py sweep --only "$ONLY" --tag pp_jp --script work/pp/vmstale.lua --jobs 2 > work/pp/jp_$1.log 2>&1
echo done $1
