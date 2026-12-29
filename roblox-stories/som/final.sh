#!/bin/bash
set -e
ffmpeg -y -loglevel error -i mix15_raw.wav -af "volume=5.4dB,aresample=192000,alimiter=limit=0.85:attack=2:release=60:level=false,aresample=48000" -c:a pcm_s24le master.wav
ffmpeg -hide_banner -nostats -i master.wav -af ebur128=peak=true -f null - 2>&1 | tail -n 13 | grep -E 'I:|Peak:|LRA:'
