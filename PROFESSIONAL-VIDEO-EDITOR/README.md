# PROFESSIONAL-VIDEO-EDITOR (PVE)

Editor de vídeo automático guiado pelo estilo de 6 edições de referência. Recebe um vídeo bruto e entrega
o vídeo editado — cortes, zooms, transições, efeitos, legendas animadas, sound design, música, cor e
exportação — com **um plano legível** explicando cada decisão e um **relatório de QC**.

```bash
bash SCRIPTS/install.sh                                     # uma vez por máquina/container
.venv/bin/python SCRIPTS/edit.py meu_video.mp4 --name ep1   # tudo automático
```

Saídas: `EXPORTS/ep1_<perfil>_<plataforma>_<altura>p.mp4`, `PROJECTS/ep1/plan.md` (o que foi feito e por
quê), `PROJECTS/ep1/qc.md` (loudness, true-peak, resolução, fps, bitrate, sincronia som/imagem, quadros
pretos/congelados) e um contact sheet.

## Como ele edita

1. **Analisa** o vídeo (specs, HDR, rotação), o áudio (loudness, silêncios, impactos, batidas, seções), a
   fala (transcrição por palavra com faster-whisper, corrigida pelos silêncios reais), a imagem (rostos,
   cortes de cena, HUD, movimento, nitidez) e os momentos (ênfases, mudanças de assunto, números, perguntas,
   humor, suspense).
2. **Classifica** o conteúdo e escolhe o perfil: `entertainment`, `gameplay`, `cinematic`, `documentary`,
   `animation`, `horror` × `shorts` (9:16) / `youtube` (16:9).
3. **Planeja** (`plan.json` + `plan.md`): remove pausas e muletas, decide reframe/canvas (sem upscale
   artificial), transições nos pontos certos, punch-ins nas ênfases, efeitos com orçamento por minuto,
   legendas por palavra, SFX no quadro exato de cada evento, música (com beat-sync se tiver pulso).
4. **Renderiza**: cortes exatos por quadro → câmera/transições/FX com motion blur real → legendas ASS →
   mix (voz tratada, SFX, música com ducking, −14 LUFS, true-peak ≤ −1 dBTP) → cor (LUT + grão/vinheta) →
   H.264/H.265 + AAC.
5. **Revisa** (QC) e aponta qualquer problema.

## Ferramentas incluídas

| Script | Para quê |
|---|---|
| `SCRIPTS/edit.py` | edição completa de um vídeo (`--plan-only`, `--from-plan`, `--recipe`, `--music`, …) |
| `SCRIPTS/beat_montage.py` | montagem de vários clipes cortada na batida de uma música |
| `SCRIPTS/motion.py` | renderiza templates de motion graphics (Remotion) com alpha |
| `SCRIPTS/title3d.py` | título 3D real no Blender (gold/chrome/neon/plastic) |
| `SCRIPTS/preview_transitions.py` | prévia de todas as transições |
| `SCRIPTS/build_assets.py` | (re)gera SFX, trilhas, LUTs, texturas e overlays próprios (CC0) |
| `SCRIPTS/install.sh` | instalação reprodutível e verificada |

## Estrutura

```
REFERENCE_STYLE_BIBLE.md  análise das referências: técnicas, tempos, regras (base de tudo)
CLAUDE.md                 procedimento que o Claude segue ao receber um vídeo
INSTALL.md                versões, licenças, o que não foi instalado e por quê
CONFIG/                   perfis (gênero + plataforma), estilos de legenda, presets de exportação
PRESETS/                  receitas de efeitos (impact_moment, reveal, irony_bw, time_skip, …)
TRANSITIONS/              catálogo de transições (+ previews gerados)
EFFECTS/                  catálogo de efeitos (+ LUTs geradas)
SOUND_EFFECTS/ MUSIC/     SFX e trilhas próprias (geradas) · MUSIC/user/ para suas músicas licenciadas
OVERLAYS/ FONTS/ ASSETS/  texturas/clipes de luz · fontes OFL · modelo de rosto
TEMPLATES/remotion/       motion graphics (React + GSAP + Three.js)
SCRIPTS/                  código (pacote pve/) e ferramentas
PROJECTS/ EXPORTS/ CACHE/ trabalho, entregas e cache (fora do git)
```

## Testado

Cada caminho foi rodado de ponta a ponta com QC sem avisos: talking head vertical (face-track,
legendas palavra-a-palavra, CTA), gameplay horizontal → vertical (fit com fundo desfocado, transições
no corte, impactos), documentário 16:9 com pausas (xfade em mudança de assunto, música com ducking),
receitas, motion graphics com alpha, texturas em modo screen e montagem na batida.

## Licenças

Código e assets gerados: próprios do projeto (SFX/trilhas/LUTs/overlays em CC0). Fontes: SIL OFL.
Dependências: ver `INSTALL.md` — **atenção à licença do Remotion para empresas com mais de 3 pessoas**.
As referências serviram só para extrair técnicas; nenhuma marca d'água, logo, handle, música ou arte
delas está no projeto.
