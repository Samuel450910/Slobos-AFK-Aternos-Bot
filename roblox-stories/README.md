# Nessa escola, cada sala tem uma regra diferente...

Código-fonte da animação 3D (Roblox Stories, 1080x1920, animada a 24 fps e entregue em 1,5x), feita com Blender e Python.

| Pasta | Conteúdo |
|---|---|
| `cena/` | personagens, cenários, planos, linha do tempo e renderização (Blender 5.2, Cycles) |
| `audio/` | falas finais em WAV, tempos das palavras e scripts de geração das vozes |
| `som/` | música (fluidsynth), efeitos sintetizados, mixagem, legendas e montagem final |

## Refazer o vídeo

Os scripts usam um caminho fixo para a pasta de trabalho: troque `/tmp/claude-0/s/214345447216/scratchpad`
pela sua pasta, com `proj/` = `cena/`, `audio/` = `audio/` e `mix/` = `som/`.

1. `python3 proj/textures.py` gera as texturas.
2. `blender -b -P proj/render.py -- full` renderiza os quadros (continua de onde parou). Depois, `blender -b -P proj/extra.py` faz os quadros extras do encerramento.
3. `python3 mix/music.py` e `python3 mix/mix.py` geram vozes e efeitos; `rubberband -T 1.5` acelera `vozstem.wav` e `fxstem.wav` para `voz15.wav` e `fx15.wav`.
4. `python3 mix/mix15.py` junta tudo com a música escolhida (`user_music.wav`, não incluída aqui) e `mix/final.sh` ajusta o volume.
5. `python3 mix/post.py full video.mp4` aplica cor e legendas e gera a imagem em 1,5x (36 fps).

Dependências: Blender 5.2, ffmpeg, fluidsynth com FluidR3_GM, rubberband, fonte Inter, `skia-python`, `opencv-python`, `scipy`, `soundfile`, `mido`.
