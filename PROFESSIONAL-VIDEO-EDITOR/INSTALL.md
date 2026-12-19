# Instalação

```bash
bash SCRIPTS/install.sh                  # tudo (idempotente; pula o que já existe)
bash SCRIPTS/install.sh --whisper small  # + pré-baixa o modelo de transcrição
bash SCRIPTS/install.sh --no-blender     # sem Blender (título 3D só via Remotion)
```

> **Ambiente efêmero.** Este sistema foi montado num container de nuvem do Claude Code, não no seu
> computador. O que está no git (código, configs, fontes, catálogos) persiste; o que é instalado/gerado
> (`.venv`, Blender em `/opt`, `node_modules`, SFX/LUTs/overlays gerados, modelos baixados) é recriado
> pelo `install.sh` em qualquer máquina Linux x86_64 nova.

## O que é usado, versão e licença

Tudo gratuito e de uso comercial permitido, **exceto a observação do Remotion abaixo**.

| Ferramenta | Versão | Para quê | Licença |
|---|---|---|---|
| FFmpeg / FFprobe (do sistema) | 6.1.1 | decodificar, cortar, xfade, legenda (libass), cor (lut3d), x264/x265, AAC, medições EBU R128 | LGPL/GPL |
| Python | 3.13 | pipeline | PSF |
| numpy / scipy | 2.3.5 / 1.18.1 | DSP, imagem | BSD |
| numba | 0.67.0 | dependência do librosa (0.68.1 tem regressão que derruba `librosa.util.localmax` — travado) | BSD |
| librosa | 1.1.0 | batidas, onsets, energia, seções musicais | ISC |
| soundfile / pyloudnorm | 0.14.0 / 0.2.0 | WAV, loudness LUFS | BSD / MIT |
| noisereduce, pydub | 3.0.3, 0.25.1 | limpeza de ruído / utilitários de áudio (disponíveis; a cadeia padrão usa filtros FFmpeg) | MIT |
| opencv-python-headless | 4.14.0.94 | análise de quadros, rosto (DNN), warps, FX | Apache-2.0 |
| PyAV | 15.1.0 | exigido pelo faster-whisper (PyAV 16+ quebra a API usada) | BSD |
| faster-whisper (+ CTranslate2 4.9.4) | 1.2.1 | transcrição com tempo por palavra (modelo `small` em `CACHE/huggingface`) | MIT |
| MoviePy | 2.2.1 | disponível para scripts ad hoc (o pipeline usa FFmpeg direto, mais preciso) | MIT |
| Pillow, PyYAML, matplotlib | 11.3.0, 6.0.5, 3.11.2 | medir texto, configs, gráficos de QA | HPND / MIT / PSF |
| Modelo de rosto res10 SSD (OpenCV) | 2017-08-30 | reframe vertical seguindo o rosto, legendas que evitam o rosto | BSD/Apache (OpenCV samples) |
| Node.js (do sistema) | 22.23 | motion graphics | MIT |
| Remotion (+ @remotion/three) | 4.0.550 | templates de motion graphics em React renderizados com alpha | **Remotion License** — ver abaixo |
| GSAP | 3.15.1 | curvas de easing dos templates | gratuito (inclusive plugins, desde 2025) |
| Three.js / @react-three/fiber | 0.187.0 / 9.8.2 | título 3D web | MIT |
| React | 19.3.1 | templates | MIT |
| Chromium headless shell (do sistema, `/opt/pw-browsers`) | build Playwright 1243 | renderizador do Remotion | BSD |
| Blender | 5.2.6 LTS | título 3D real (Cycles CPU) | GPL (o conteúdo gerado é seu) |
| ImageMagick (do sistema) | 6.9.12 | já existia; não é necessário ao pipeline | Apache-2.0 |
| Fontes (`FONTS/`) | — | Anton, Bangers, Bebas Neue, Creepster, DM Serif Display, Luckiest Guy, Montserrat, Permanent Marker, Poppins, Special Elite | SIL OFL 1.1 (`FONTS/LICENSE-OFL.txt`) |
| SFX, trilhas, LUTs, texturas, overlays | — | gerados proceduralmente por `SCRIPTS/build_assets.py` | CC0 (originais do PVE) |

### ⚠️ Remotion — licença
O Remotion é gratuito para **pessoas físicas, organizações sem fins lucrativos e empresas com até 3
funcionários**. Empresas maiores precisam de uma *Company License* paga (remotion.pro/license). Se for o
seu caso, use só os outros caminhos (legendas ASS, Blender) ou adquira a licença — todo o resto do
sistema funciona sem o Remotion (`install.sh --no-remotion`).

## O que NÃO foi instalado (e por quê)

| Item pedido | Decisão |
|---|---|
| openai-whisper + PyTorch | redundante: faster-whisper faz o mesmo (mesmos modelos) mais rápido e sem ~2 GB de PyTorch |
| Alinhador forçado separado (aeneas/WhisperX) | faster-whisper já dá tempo por palavra; o PVE ainda corrige as bordas das palavras com os silêncios medidos (`refine_with_silences`) |
| Analisadores de batida extras (madmom, essentia) | librosa já cobre tempo/batidas/downbeats/onsets/seções (validado nos testes); os extras adicionariam dependências pesadas sem ganho para este fluxo |
| PySceneDetect | removido: exigia `opencv-python` completo (conflito com o headless); detecção de cortes própria |
| `magick` (ImageMagick 7) | o sistema tem IM 6 (`convert`); o pipeline não depende de ImageMagick |
| GSAP Club / plugins pagos | desnecessário (GSAP é gratuito; só a parte de easing é usada) |
| RNNoise model (`arnndn`) | opcional: o perfil usa `afftdn`; para ruído forte, coloque um modelo `.rnnn` em `ASSETS/models/rnnoise/sh.rnnn` |
| Bibliotecas de SFX/música de terceiros | não baixadas: licenças variam. Use `MUSIC/user/` para músicas que você tem direito de usar |

## Verificação rápida

```bash
.venv/bin/pip check
ffmpeg -hide_banner -filters | grep -E " (subtitles|lut3d|xfade|loudnorm) "
blender --version | head -1
node TEMPLATES/remotion/render.mjs KineticTitle '{"text":"TESTE"}' CACHE/teste.png
.venv/bin/python SCRIPTS/preview_transitions.py
```
