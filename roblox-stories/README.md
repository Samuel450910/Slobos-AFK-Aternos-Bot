# ROBLOX STORIES

Curta 3D vertical (1080×1920, 24 fps, 72,8 s): **"NESSE MUNDO, EU NÃO POSSO SAIR DA CIDADE..."**

Tudo é gerado por código: modelos, cenários, animação, rosto com sincronia labial, música, efeitos e legendas. Nenhuma imagem pronta, amostra de áudio ou música de terceiros entra no vídeo.

## Como gerar

```bash
pip install bpy numpy scipy scikit-image skia-python opencv-python-headless OpenEXR soundfile   # Python 3.13
export RB_WORK=/caminho/da/pasta/de/trabalho      # ~8 GB livres; coloque aqui LilitaOne-Regular.ttf (Google Fonts, licença OFL)
mkdir -p $RB_WORK/{tex,faces,vo,t}
ffmpeg -i voz/full11.flac $RB_WORK/vo/full11.wav && cp voz/full11*.json $RB_WORK/vo/
cd src
python3 vo_build.py        # narração na linha do tempo + legendas + lip sync
python3 audio.py           # trilha, efeitos e mixagem
./render_all.sh            # render dos 35 planos (retoma de onde parou; ~2 h em 4 núcleos, sem GPU)
./montar.sh                # tratamento de imagem, legendas, transições e MP4 final
```

## Arquivos (`src/`)

| Arquivo | O que faz |
|---|---|
| `shots.py` | Os 35 planos: atuação, câmera e luz, com o tempo global de cada um |
| `decorar.py`, `face.py` | Decorar: corpo, roupa, espada, caminhada, corrida e rosto expressivo |
| `invertido.py` | O INVERTIDO: malha, esqueleto, gosma e locomoção em paredes e teto |
| `sets.py`, `sets2.py` | Cidade viva e abandonada, barreira, beco, galeria, corredor, sala de monitoramento |
| `screens.py` | Imagens das câmeras e mensagens dos monitores, feitas a partir dos próprios planos |
| `synth.py`, `audio.py` | Instrumentos, efeitos e trilha original |
| `post.py`, `finish.py` | Neblina, cor, grão, transições, legendas e cartela "PARTE 2?" |
| `render.py`, `sheet.py`, `mixcheck.py` | Render retomável, folha de contato e conferência de níveis |
| `refs.py` | Folhas de referência dos personagens em vários ângulos e expressões |

Prévia rápida de um plano: `python3 render.py s17 --res 270 --spp 8 --at .1,.5,.9 --out prev && python3 sheet.py folha.png s17`

## Voz

Narração sintética do modelo aberto Qwen3-TTS (VoiceDesign), rodado localmente (`voz/gerar_voz.py`). `voz/full11.flac` é a gravação usada. Para trocar por outra voz, substitua esse arquivo e ajuste os tempos em `vo_build.py` (`PH`).
O `voz/ele.py` gera `full11.flac` a partir de `full11_bruto.flac`: deixa claro o "ele" de "percebi que ele tinha chegado", que saiu engolido na gravação.
