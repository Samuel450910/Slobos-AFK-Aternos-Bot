# Catálogo de efeitos

Tudo que o PVE sabe fazer, onde está implementado e **para que serve**. Nenhum efeito é aplicado
"porque existe": o planner só usa um efeito quando um momento do vídeo pede (ênfase, impacto, mudança de
assunto, ritmo parado, ironia…), e cada uso fica justificado em `PROJECTS/<nome>/plan.md`.

Legenda da coluna **Origem**: `ref` = técnica medida nas referências (ver `REFERENCE_STYLE_BIBLE.md`);
`ext` = extensão para perfis que o briefing pediu e que as referências não cobrem.

## 1. Movimento de câmera (render engine — `SCRIPTS/pve/render/engine.py`, `fx.py`)

Todo movimento é uma única transformação afim por quadro (sem reamostrar duas vezes → sem perda de nitidez),
com **motion blur real** (média de sub-quadros, obturador 180°) quando o deslocamento passa de 3 px.

| Efeito | Propósito | Origem | Onde |
|---|---|---|---|
| Punch-in de ênfase | destacar palavra-chave (×1.06–1.18) | ref 085f 37.1 s, c290 37.96 s | planner: `zoom.emphasis_punch` |
| Punch-in de impacto | golpe/grito/explosão (×1.3–1.5 em 3–4 frames) | ref 570c 9.38 s, 13.39 s | planner: `zoom.impact_punch`, receita `impact_moment` |
| Zoom alternado em jump-cut | esconder o pulo do corte de fala | ref 17cc | planner: `zoom.jumpcut_alternate` |
| Drift (zoom lento contínuo) | manter vida em plano parado | ref 17cc / ext | planner: `zoom.drift` |
| Zoom de ritmo | nada visual muda há > `max_static` s | ref (regra 2–4 s) | planner: `pacing.max_static` |
| Camera shake | impacto físico | ref c290 montagem | planner: `shake.on_impacts`, receitas |
| Push-in lento | suspense | ref 570c 22.6 s | receita `suspense_build`, perfil horror |
| Reframe com rastreio de rosto | vertical a partir de horizontal sem cortar a pessoa | ref (todos vert.) | `reframe: face_track` (OpenCV DNN) |
| Fit com fundo desfocado | fonte de outro formato sem cortar HUD | ref 570c/c290 | `reframe: fit_blur` |

## 2. Transições — ver `TRANSITIONS/catalog.yaml` (+ previews: `SCRIPTS/preview_transitions.py`)

15 no corte (zoom in/out, whip ×4, spin, flash branco/preto, glitch, RGB split, blur, light leak, burn,
velocity) + 7 sobrepostas (fade, fadeblack, fadewhite, smoothleft, circleopen, radial, smoothup).
Sempre com SFX alinhado ao corte (meta ≥ 85% de sincronia; as referências têm 86–90%).

## 3. Efeitos de imagem (pixel — `fx.py`, eventos do plano)

| Efeito | Evento | Propósito | Origem |
|---|---|---|---|
| Tinta monocromática (vermelho) | `tint` | ênfase muito forte | ref 17cc 12.45 s |
| Preto e branco | `bw` | flashback / ironia | ref 085f 16.4 s |
| Noite / escurecer | `night` | virada para suspense | ref 570c 22.6 s |
| Flash que decai | `flash` | impacto, revelação | ref c290 47.4 s |
| Light leak procedural | `leak` | respiro, troca leve | ref 17cc 6.9 s |
| Glow | `glow` | look de animação/sonho | ref (CapCut "Glow 2") |
| Aberração cromática / RGB split | `chromatic` | energia, falha | ref 085f/eb9b (CRT) |
| Glitch (blocos + canais) | transição `glitch` | erro, tensão | ref |
| Lens flare | `flare` | brilho/revelação | ext |
| Desfoque radial / direcional | dentro de zoom/whip | velocidade | ref |

## 4. Cor e luz (export — `SCRIPTS/pve/render/export.py`)

LUTs 3D próprias (33³, `.cube`, geradas por `build_assets.py`), aplicadas com **força** (mistura com o
original) + contraste/saturação + nitidez (unsharp) + vinheta + grão, por perfil:

`neutral_clean` · `vivid_pop` · `teal_orange` · `doc_neutral` · `horror_cold` · `warm_film` ·
`bw_contrast` · `night_blue` · `vintage_fade` · `bleach_bypass`

Fonte HDR é convertida para SDR BT.709 (tonemap) no conform; toda saída é marcada BT.709.

## 5. Texto e gráficos

* **Legendas animadas (ASS/libass)** — `CONFIG/caption_styles.yaml`: `bold_pop`, `clean_bold`,
  `gameplay_condensed`, `hook_top`, `title_card`, `cinematic_serif`, `documentary`, `cartoon_bounce`,
  `horror_type`, `cta`, `timeskip_card`. Palavra ativa destacada, palavras importantes maiores e com cor
  alternada, entrada pop/bounce/fade/typewriter, quebra de linha medida com a fonte real, posição que evita
  rosto, HUD (modo fit) e a interface das plataformas; hook/CTA escolhem um lugar livre (custo mínimo).
* **Motion graphics (Remotion + GSAP + Three.js)** — `TEMPLATES/remotion`: `KineticTitle`, `LowerThird`,
  `Callout`, `Counter`, `TimeSkipCard`, `Title3D`. Renderizados com alpha (ProRes 4444) e compostos no export.
* **Título 3D real (Blender/Cycles)** — `SCRIPTS/title3d.py`: extrusão + bisel, estilos gold/chrome/neon/plastic.
* **Contadores de número na legenda** — números citados na fala (ref 17cc 7.7 s).

## 6. Overlays de textura (`OVERLAYS/`)

`clips/`: `light_leak_magenta`, `light_leak_warm`, `fire_burn`, `gradient_90s`, `bokeh_particles` (MP4
opacos, usados com `"blend": "screen"` em `motion_overlays`); `textures/`: papel quadriculado, papel
amassado, vinheta (ref 17cc infográficos em papel).

## 7. Som (ver `SOUND_EFFECTS/library.json`, `MUSIC/`)

32 SFX próprios (CC0): whooshes ×8, impactos ×5, UI ×8, comédia ×4, risers ×2, glitches ×2, suspense ×2,
ambiente ×1 — cada um com o instante do "hit" medido, para cair exatamente no quadro do evento.
Cadeia de voz (passa-alta, redução de ruído FFT, EQ, de-esser, compressor), música com nível relativo à
voz + ducking sob a fala, loudness −14 LUFS com limitador true-peak (oversampling 4×).

## O que **não** existe (e por quê)

* **Rastreio de objeto arbitrário para "grudar" texto** — só rostos são rastreados. O `Callout` aponta para
  coordenadas fixas definidas no plano.
* **Profundidade real / desfoque por mapa de profundidade** — não há modelo de profundidade instalado; o
  "fundo desfocado" é o preenchimento do modo `fit_blur`.
* **Remoção de fundo / recorte de personagem** (visto em eb9b) — exigiria um modelo de segmentação
  (ex.: rembg/U²-Net, ~170 MB); não instalado por não ser necessário ao fluxo automático.
