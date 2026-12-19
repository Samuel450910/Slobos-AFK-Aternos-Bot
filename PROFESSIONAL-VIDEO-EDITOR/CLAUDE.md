# PROFESSIONAL-VIDEO-EDITOR — instruções para o Claude

Este diretório é um sistema de edição de vídeo automático (PVE). Quando o usuário enviar um vídeo
(ou pedir uma edição), **siga este procedimento** — não edite "no olho" com comandos soltos de FFmpeg.

## 0. Ambiente

* Python: sempre `.venv/bin/python` (dependências travadas em `CONFIG/requirements.lock.txt`).
* Se `.venv/`, `SOUND_EFFECTS/**/*.wav` ou `TEMPLATES/remotion/node_modules/` não existirem (container novo):
  `bash SCRIPTS/install.sh` (idempotente, ~1–5 min; `--no-blender` se não precisar de título 3D).
* Uploads do usuário ficam em `/root/.claude/uploads/...` — nunca os copie para dentro do repositório.
* O que o usuário recebe: `EXPORTS/<nome>_<perfil>_<plataforma>_<altura>p.mp4` + `PROJECTS/<nome>/plan.md`
  + `PROJECTS/<nome>/qc.md`. `PROJECTS/`, `EXPORTS/`, `CACHE/` **não vão para o git** (mídia do usuário).

## 1. Fluxo padrão (vídeo falado, gameplay, vlog, etc.)

```bash
# 1) analisar + planejar (≈10–20 s; whisper 'small' por padrão)
.venv/bin/python SCRIPTS/edit.py <video> --name <nome> --plan-only
# 2) LER PROJECTS/<nome>/plan.md: perfil escolhido e motivo, cortes, cada efeito com o porquê, legendas
# 3) ajustar se preciso (perfil/plataforma/receitas) e renderizar
.venv/bin/python SCRIPTS/edit.py <video> --name <nome> [--profile X --platform Y --recipe ...]
# 4) LER PROJECTS/<nome>/qc.md e OLHAR o contact sheet (EXPORTS/*_contact.jpg) antes de entregar
```

* `--profile`: `entertainment | gameplay | cinematic | documentary | animation | horror` (padrão: automático)
* `--platform`: `shorts` (9:16) | `youtube` (16:9) (padrão: automático — vertical ou ≤ 75 s → shorts)
* `--preset`: `shorts_1080p/1440p/4k`, `youtube_1080p/1440p/4k`, `square_1080p`, `draft`
* `--music arquivo` (só música licenciada/autorizada), `--hook "texto"`, `--cta "texto"` / `--no-cta`,
  `--no-captions`, `--lang pt|en`, `--fps 30` (só reduz), `--reframe face_track|fit_blur|fit_black|center_crop|none`
* `--recipe nome@seg[:dur]` (repetível) — receitas de `PRESETS/recipes.yaml`: `impact_moment`, `emphasis_red`,
  `reveal`, `irony_bw`, `time_skip`, `comedic_beat`, `suspense_build`, `glitch_hit`, `light_leak_pass`
* Ajuste fino: edite `PROJECTS/<nome>/plan.json` (eventos, sfx, legendas, `motion_overlays`) e rode de novo
  com `--from-plan` (não re-planeja; só renderiza o que está no plano).

## 2. Outros fluxos

* **Montagem na batida** (vários clipes + música): `SCRIPTS/beat_montage.py clip1 clip2 ... --music faixa`.
* **Motion graphics** (título cinético, lower third, callout, contador, cartão de tempo, título 3D web):
  em `plan.json → motion_overlays: [{"template": "...", "props": {...}, "s": .., "e": ..}]`, ou avulso
  com `SCRIPTS/motion.py`. Texturas opacas (`OVERLAYS/clips/*.mp4`) entram com `"blend": "screen"`.
* **Título 3D real** (Blender/Cycles, ~3–5 s/quadro em 960×540 na CPU): `SCRIPTS/title3d.py "TEXTO" out.mov`.
* **Ver as transições**: `SCRIPTS/preview_transitions.py` → `TRANSITIONS/previews/_sheet.jpg`.

## 3. Regras de qualidade (não negociáveis — vêm das referências, `REFERENCE_STYLE_BIBLE.md` §6/§8)

1. Todo efeito tem propósito escrito no plano. Nada aleatório, nada repetido em sequência.
2. Todo evento visual forte tem som alinhado (meta ≥ 85% — QC mede).
3. Algo muda na tela a cada 2–4 s em fala contínua (o planner cobre com `max_static`).
4. Transições curtas (2–15 quadros); dissolve longo só em mudança de clima.
5. Legenda nunca cobre rosto/HUD/UI da plataforma; palavra ativa destacada; sincronia por palavra.
6. Áudio: −14 LUFS, true-peak ≤ −1 dBTP, voz sempre inteligível sobre música.
7. **Nunca** aumentar resolução ou FPS artificialmente; nunca exportar abaixo da qualidade da fonte.
8. Reproduzir **técnicas** — nunca marcas d'água, logos, handles, músicas ou artes de terceiros.
9. Se o QC avisar algo, corrigir antes de entregar (ou explicar ao usuário por que não dá).

## 4. Onde mexer

| Quero mudar… | Arquivo |
|---|---|
| ritmo/efeitos de um gênero | `CONFIG/profiles/<perfil>.yaml` (herda `_base.yaml`; plataforma em `shorts/youtube.yaml`) |
| estilo de legenda | `CONFIG/caption_styles.yaml` |
| qualidade de exportação | `CONFIG/export_presets.yaml` |
| combinações de efeitos | `PRESETS/recipes.yaml` |
| transições | `TRANSITIONS/catalog.yaml` + `SCRIPTS/pve/render/fx.py` |
| SFX / trilhas / LUTs / texturas | `SCRIPTS/pve/assets/*.py` → `SCRIPTS/build_assets.py` |
| templates de motion | `TEMPLATES/remotion/src/templates/*.tsx` |

Arquitetura: `probe → analysis (audio, transcribe, video, content, moments) → planner → assemble (cortes
exatos por quadro, xfade) → engine (câmera + transições + FX) → captions (ASS) → audio mix → export (cor,
legenda, overlays, x264/x265) → qc`.
