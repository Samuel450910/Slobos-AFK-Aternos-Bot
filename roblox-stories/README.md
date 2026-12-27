# ROBLOX STORIES

Curta 3D vertical (1080×1920, 24 fps, 48,3 s): **"NESSE MUNDO, EU NÃO POSSO SAIR DA CIDADE..."**

Versão 2: um narrador conta a história do Decorar em 3ª pessoa (ninguém fala em cena), visual de plástico com pinos, cidade em escala correta, planos ~1,5x mais rápidos com cortes na batida e final em corte seco, sem cartela.

Tudo é gerado por código: modelos, cenários, animação, música, efeitos, interface e legendas. Nenhuma imagem pronta, amostra de áudio ou música de terceiros entra no vídeo.

## Como gerar

```bash
pip install bpy numpy scipy scikit-image skia-python opencv-python-headless OpenEXR soundfile   # Python 3.13
export RB_WORK=/caminho/da/pasta/de/trabalho      # ~8 GB livres; coloque aqui LilitaOne-Regular.ttf e Montserrat-800.woff (licença OFL)
mkdir -p $RB_WORK/{tex,faces,vo,t}
ffmpeg -i voz/narrador.flac $RB_WORK/vo/narrador.wav && cp voz/narrador.json $RB_WORK/vo/
cd src
python3 vo_build.py        # narração na linha do tempo + tempos das legendas
python3 track.py s01 s02 s13   # posição da cabeça na tela (etiqueta de nome e "!")
python3 audio.py           # trilha, efeitos e mixagem
./render_all.sh            # render dos 35 planos (retoma de onde parou; ~2 h em 4 núcleos, sem GPU)
./montar.sh                # tratamento de imagem, legendas, transições e MP4 final
```

## Arquivos (`src/`)

| Arquivo | O que faz |
|---|---|
| `tempo.py` | Linha do tempo: duração nova de cada plano, em meias batidas a 128 bpm |
| `shots.py` | Os 35 planos: atuação, câmera e luz |
| `decorar.py`, `face.py` | Decorar: corpo, roupa, espada, caminhada, corrida e rosto expressivo |
| `invertido.py` | O INVERTIDO: malha, esqueleto, gosma e locomoção em paredes e teto |
| `sets.py`, `sets2.py` | Cidade viva e abandonada, barreira, beco, galeria, corredor, sala de monitoramento |
| `screens.py` | Imagens das câmeras e mensagens dos monitores, feitas a partir dos próprios planos |
| `synth.py`, `audio.py` | Instrumentos, efeitos e trilha original |
| `post.py`, `finish.py` | Neblina, cor, transições, zoom na batida, linhas de velocidade, interface estilo jogo e legendas |
| `render.py`, `pv.py`, `still.py`, `sheet.py`, `mixcheck.py` | Render retomável, prévias, folha de contato e conferência de níveis |
| `refs.py` | Folhas de referência dos personagens em vários ângulos e expressões |

Prévia rápida de um plano: `python3 render.py s17 --res 270 --spp 8 --at .1,.5,.9 --out prev && python3 sheet.py folha.png s17`

## Voz

Narrador sintético, gerado localmente com `voz/gerar_narrador.py`: o Piper pt_BR-faber (dados CC0) dá o sotaque brasileiro de referência e o Qwen3-TTS lê o roteiro com essa voz. `voz/narrador.flac` é a gravação usada (as nove falas em sequência) e `voz/narrador.json` traz o tempo de cada palavra (`voz/transcrever.py`). Para trocar por outra voz, substitua os dois arquivos e rode `vo_build.py` e `audio.py`: cada frase é encaixada sozinha no espaço dela (`FR`).

Versão 3: voz fina de gás hélio (`src/voz_fina.py`: timbre, altura e exagero da melodia). `VOZ=helio` antes de `vo_build.py` e `audio.py` escolhe essa voz e `VOZ=normal` volta ao narrador grave.

Versão 4: vídeo acelerado e trilha nova. `VEL=1.5` (32 s, 36 fps) ou `VEL=2` (24 s, 48 fps) antes de `vo_build.py`, `audio.py` e `montar.sh`: os quadros são os mesmos, tocados mais rápido, e o som é refeito no tempo certo. A trilha (`src/trilha_liminal.py`) é uma composição própria no clima das Backrooms; `TRILHA=suspense` volta à das versões 2 e 3. `montar.sh` também grava uma cópia `_sem_musica.mp4`, para colocar no app do YouTube uma música licenciada por lá.

Versão 5: mais calma, `VEL=1.25` (38,6 s, 30 fps), e voz no meio do caminho entre a normal e a de hélio (`VOZ=media`, o padrão).

Para usar uma música de arquivo no lugar da trilha: `TRILHA=/caminho/musica.wav` antes de `audio.py` (`MUSICA_DB` é o volume, `MUSICA_BAIXA` quanto ela baixa sob a voz). O arquivo da música não fica no repositório.
