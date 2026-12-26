#!/bin/bash
# render final completo, retomavel, com 2 processos: planos 1-29, telas da sala de monitoramento a partir deles, planos 30-35
cd "$(dirname "$0")"; L="$RB_WORK/render.log"; export L
um() { nice -n 5 python3 render.py $1 --res ${RES:-864} --spp ${SPP:-4} --threads 2 2>&1 | grep --line-buffered -E "^RB|ja pronto|Error" >> "$L"; }; export -f um
go() { printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'um {}'; }
go $(seq -f 's%02g' 1 29)
[ -e "$RB_WORK/tex/final.ok" ] || { python3 screens.py exr >> "$L" 2>&1 && touch "$RB_WORK/tex/final.ok"; }
go $(seq -f 's%02g' 30 35)
echo FIM >> "$L"
