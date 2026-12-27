#!/bin/bash
# planos renderizados -> tratamento em paralelo -> MP4 final 1080x1920
# VEL=1.5 acelera; SO=video ou SO=som faz so uma etapa
set -e; cd "$(dirname "$0")"; OUT="${1:-$RB_WORK/video_final.mp4}"; mkdir -p "$RB_WORK/fin"
# so refaz o plano cujo tratamento ficou mais velho que os quadros, as legendas ou o codigo
velho() { m="$RB_WORK/fin/$1.mkv"; for x in finish.py post.py tempo.py "$RB_WORK/vo/words.json" "$RB_WORK/exr/$1"; do [ -e "$x" ] && [ ! "$m" -nt "$x" ] && { rm -f "$m"; echo $1; return; }; done; true; }
[ "$SO" = som ] || for n in ${PLANOS:-$(seq -f 's%02g' 1 35) fim}; do velho $n; done | VEL=1 xargs -r -P ${J:-4} -n 1 python3 finish.py 2>&1 | grep -E "^FIN|Error" || true
[ -n "$PLANOS" ] && exit 0
(seq -f 's%02g' 1 35; echo fim) | sed "s|.*|file '$RB_WORK/fin/&.mkv'|" > "$RB_WORK/fin/lista.txt"
export VEL=${VEL:-1}; V="${VIDEO:-$RB_WORK/fin/video_$VEL.mp4}"; [ "$SO" = som ] || ffmpeg -y -v error -f concat -safe 0 -i "$RB_WORK/fin/lista.txt" \
  -vf "setpts=N/(24*$VEL*TB),scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -r $(python3 -c 'import tempo; print(round(tempo.FPS, 3))') -c:v libx264 -preset ${PRESET:-medium} -crf 17 -maxrate 14M -bufsize 28M -profile:v high \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv "$V"
[ "$SO" = video ] && exit 0
# volume: perto de -14 LUFS (padrao do YouTube), so com ganho fixo e pico ate -1 dBTP, para nao encher o silencio da revelacao
som() {   # mixagem, arquivo final
  G=$(ffmpeg -hide_banner -nostats -i "$1" -af loudnorm=print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' | python3 -c "import json,sys; d=json.load(sys.stdin); print(round(min(-14-float(d['input_i']), -1-float(d['input_tp'])), 2))")
  ffmpeg -y -v error -i "$V" -i "$1" -map 0:v -map 1:a -c:v copy -af "volume=${G}dB,aresample=48000" -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t $(python3 -c 'import tempo; print(tempo.F_TOT/tempo.FPS)') "$2"
  ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames -of csv=p=0 "$2"; }
som "$RB_WORK/vo/mix_raw.wav" "$OUT"; [ -e "$RB_WORK/vo/mix_sem_musica.wav" ] && som "$RB_WORK/vo/mix_sem_musica.wav" "${OUT%.mp4}_sem_musica.mp4"; true
