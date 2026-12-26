#!/bin/bash
# render final completo, retomavel: planos 1-29, telas da sala de monitoramento a partir deles, planos 30-35
cd "$(dirname "$0")"; L="$RB_WORK/render.log"
go() { for s in "$@"; do nice -n 5 python3 render.py $s --res ${RES:-864} --spp ${SPP:-5} 2>&1 | grep --line-buffered -E "^RB|ja pronto|Error" >> "$L"; done; }
go $(seq -f 's%02g' 1 29)
[ -e "$RB_WORK/tex/final.ok" ] || { python3 screens.py exr >> "$L" 2>&1 && touch "$RB_WORK/tex/final.ok"; }
go $(seq -f 's%02g' 30 35)
echo FIM >> "$L"
