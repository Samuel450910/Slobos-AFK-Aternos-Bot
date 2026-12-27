#!/bin/bash
# planos renderizados -> tratamento em paralelo -> MP4 final 1080x1920
set -e; cd "$(dirname "$0")"; OUT="${1:-$RB_WORK/video_final.mp4}"
# so refaz o plano cujo tratamento ficou mais velho que os quadros, as legendas ou o codigo
velho() { m="$RB_WORK/fin/$1.mkv"; for x in finish.py post.py tempo.py "$RB_WORK/vo/words.json" "$RB_WORK/exr/$1"; do [ -e "$x" ] && [ ! "$m" -nt "$x" ] && { rm -f "$m"; echo $1; return; }; done; true; }
for n in ${PLANOS:-$(seq -f 's%02g' 1 35) fim}; do velho $n; done | xargs -r -P ${J:-4} -n 1 python3 finish.py 2>&1 | grep -E "^FIN|Error" || true
[ -n "$PLANOS" ] && exit 0
(seq -f 's%02g' 1 35; echo fim) | sed "s|.*|file '$RB_WORK/fin/&.mkv'|" > "$RB_WORK/fin/lista.txt"
# volume: perto de -14 LUFS (padrao do YouTube), so com ganho fixo e pico ate -1 dBTP, para nao encher o silencio da revelacao
G=$(ffmpeg -hide_banner -nostats -i "$RB_WORK/vo/mix_raw.wav" -af loudnorm=print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' | python3 -c "import json,sys; d=json.load(sys.stdin); print(round(min(-14-float(d['input_i']), -1-float(d['input_tp'])), 2))")
ffmpeg -y -v error -stats -f concat -safe 0 -i "$RB_WORK/fin/lista.txt" -i "$RB_WORK/vo/mix_raw.wav" -map 0:v -map 1:a \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 17 -maxrate 12M -bufsize 24M -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -af "volume=${G}dB,aresample=48000" \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t $(python3 -c 'import tempo; print(tempo.F_TOT/24)') "$OUT"
echo; ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames -of csv=p=0 "$OUT"
