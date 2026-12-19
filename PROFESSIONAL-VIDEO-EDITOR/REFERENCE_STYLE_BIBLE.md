# REFERENCE STYLE BIBLE

Este documento registra **somente o que foi observado e medido** nos 6 vídeos de referência enviados.
Toda característica abaixo tem origem em um timestamp ou em uma métrica. Nada foi inventado.
É a régua de qualidade e estilo para todas as edições feitas por este sistema.

---

## 0. Como a análise foi feita

| Etapa | Ferramenta | O que mediu |
|---|---|---|
| Specs técnicas | `ffprobe` | resolução, fps, codec, bitrate, áudio |
| Cortes | FFmpeg `select=gt(scene,0.25)` + diferença absoluta por frame (OpenCV) | cortes secos e mudanças bruscas |
| Movimento de câmera | OpenCV: features + optical flow Lucas-Kanade + `estimateAffinePartial2D` por frame | zoom (escala), pan (translação px/frame), rotação, shake (inversões de sinal rápidas) |
| Flashes | Luminância média por frame (saltos > 30 níveis) | flashes brancos/luz |
| Motion blur | Variância do Laplaciano (5% mais borrados) | quadros com blur de movimento |
| Áudio | librosa + pyloudnorm | LUFS integrado, pico, tempo/batidas, onsets, separação harmônico/percussivo |
| Sincronia A/V | cruzamento entre eventos visuais e onsets de áudio (±100 ms) | se cada transição tem som |
| Fala | faster-whisper (`small`) | transcrição, idioma, ritmo |
| Inspeção visual | tiras de quadros a 10–20 fps em cada evento detectado | identificação da técnica exata |

**Observação crítica sobre o material:** 5 dos 6 arquivos são **gravações de tela do CapCut mobile** (prévia do vídeo + linha do tempo). As métricas foram calculadas **recortando apenas a janela de prévia**, ou seja, o vídeo editado em si. A interface do CapCut, a linha do tempo e o encerramento animado do TikTok (logo + @usuário, presente nos 6 arquivos) **não fazem parte do estilo** e **não devem ser reproduzidos**.

A linha do tempo do CapCut em `d54d7a7d` expõe nomes de efeitos usados: **Fisheye**, **90s Graphic CRT**, **Glow 2**, **Graphs**.

---

## 1. O corpus

| ID | Formato | Duração | Idioma | Conteúdo | Gênero |
|---|---|---|---|---|---|
| `17cc4aa3` | 576×1024, 30 fps | 20.5 s | PT-BR | Portfólio "Antes/Depois" de editor: talking head explicando algoritmo de redes sociais | Talking head / educativo dinâmico |
| `570c6eb4` | 576×1024 (prévia 16:9) | 34.4 s | PT-BR | Intro de vídeo de Minecraft ("usando xray até ser banido") | Gameplay / entretenimento |
| `c290697e` | 576×1026 (prévia 16:9) | 55.7 s | EN | Intro de vídeo de Roblox "Resort Tycoon 2" com narração | Gameplay / YouTube |
| `085f5625` | 576×1024 (prévia ~5:4) | 122.5 s | EN | "Day 1 of learning how to edit": gameplay Roblox com memes | Gameplay / humor (meme edit) |
| `eb9bc8a5` | 576×1024 | 26.5 s | PT-BR | "pov: você tem as melhores transições do YouTube": thumbnail que vira vídeo | Talking head / transições |
| `d54d7a7d` | 830×576 (prévia 4:3) | 15.0 s | EN | Intro de personagem ("Rezo the Bozo") | Intro / motion graphics |

Especificação técnica comum: H.264 yuv420p BT.709, 30 fps, AAC 44.1 kHz estéreo 128 kbps.
Bitrate de vídeo baixo (0.42–0.67 Mbps) — típico de reupload do TikTok. **Nosso padrão de exportação deve ser muito superior** (ver §9).

---

## 2. O DNA comum (o que TODAS as referências compartilham)

1. **Vertical, curto, 30 fps.** 9:16 como entrega; conteúdo de origem frequentemente 16:9 encaixado. Duração 15–60 s (um caso de 2 min).
2. **Gancho nos primeiros 0–3 s.** Sempre há texto ou evento visual antes de 1 s: legenda palavra-a-palavra desde 0.0 s (`17cc`, `570c`), handle digitado letra a letra (`c290` 0.0–2.0 s), fade-in a partir do branco (`085f` 0.0–0.4 s), cabeçalho "pov:" fixo (`eb9b`).
3. **Narração conduz, música sustenta.** Todos têm voz. Há cama musical/ambiente por baixo (razão harmônico/percussivo 1.7–2.8). A edição segue a fala, não a música.
4. **Todo evento visual tem som.** Nos três vídeos mais polidos, **86–90% dos eventos visuais têm um onset de áudio em ±100 ms** (`17cc` 6/7, `570c` 9/10, `c290` 7/8). Transição muda → som de impacto/whoosh. Isso é a regra mais importante do estilo.
5. **Transições curtas e com propósito.** 0.1–0.5 s na maioria. Transição longa (1.5 s) só para mudança de clima (dia→noite em `570c`).
6. **Legendas curtas, centrais, brancas com contorno.** Uma palavra ou frase curta por vez; destaque por tamanho/cor apenas em palavras-chave.
7. **Inserções visuais a cada 2–4 s.** Sticker/emoji, gráfico, cartão de texto, recorte de meme, stock footage — quebram planos longos de gameplay/talking head.
8. **Cor natural com momentos estilizados.** A imagem base quase não é gradada; a cor vira ferramenta narrativa pontual (vermelho de ênfase, P&B, dia→noite, gradiente arco-íris).
9. **Encerramento com CTA.** "PLEASE SUBSCRIBE" (`c290`), "LIKE AND SUBSCRIBE FOR PART 2" (`085f`), handle com glow (`eb9b`), "Faça seu orçamento" (`17cc`).

---

## 3. Catálogo de técnicas observadas (com parâmetros medidos)

### 3.1 Zooms e movimentos de câmera

| Técnica | Onde | Parâmetros medidos |
|---|---|---|
| **Punch-in (zoom de impacto)** | `570c` 9.38 s (escala ×3.33 em 3 frames), `570c` 13.39 s (×1.85 em 7 frames), `085f` 37.1 s (×1.19 em 5 frames), `c290` 37.96 s (×1.2), 46.83 s (×1.28) | 0.1–0.23 s; ×1.2 para ênfase leve, ×1.8–3.3 para "mergulho" no objeto; acompanha motion blur |
| **Micro-zoom pulsado** | `c290` 0.65–1.73 s | 6 pulsos ×1.02–1.07 de 0.1 s cada (no ritmo da digitação do handle) |
| **Zoom-out com blur (saída de close)** | `17cc` 2.4–2.7 s (rosto em close extremo desfocado → enquadramento normal) | ~0.3 s, blur forte que limpa |
| **Encolher até sumir (shrink to black)** | `085f` 63.0–64.9 s (×0.83, com P&B), `085f` 10.4–12 s (quadro encolhe e fica emoldurado em preto) | 0.8–1.5 s; usado como "fim de cena/ironia" |
| **Whip pan com blur direcional** | `17cc` 3.7–4.2 s (pan horizontal no infográfico), `17cc` 5.1–5.3 s | >25 px/frame, blur de movimento horizontal |
| **Shake / tremor** | `570c` 13.2 s, 15.5 s, 17.3 s; `085f` 8.1–10.4 s, 118.4–120 s; `c290` 43.1–45.4 s | janelas de 0.2–0.5 s, sempre junto de impacto/som |
| **Rotação de impacto** | `17cc` 9.27–9.57 s (rotação + luz de fogo), `570c` 3.31 s, 5.81 s | 1.5–5°, 2–4 frames |

### 3.2 Transições

| Transição | Onde | Descrição |
|---|---|---|
| **Flash branco** | `c290` 2.0–2.6 s (dip to white), 47.4 s; `d54d` 4.6 s; `085f` 0.0 s (abre do branco) | 2–6 frames de branco; abertura em fade do branco ~0.4 s |
| **Light leak / prisma** | `17cc` 6.9–7.3 s (vazamento magenta/roxo arco-íris com blur) | ~0.4 s, cor saturada sobre imagem desfocada |
| **Fogo / burn com rotação** | `17cc` 9.3–9.6 s (overlay laranja-vermelho, rotação, blur) | ~0.3 s, forte |
| **Zoom-through (atravessa o logo)** | `c290` 2.4–2.9 s | zoom radial com blur até branco, revelando a cena seguinte |
| **Dissolve / cross-fade** | `570c` 22.6–24.0 s (dia → noite), `c290` 5.0–5.5 s (logo → gameplay) | 0.5–1.5 s, só em mudança de clima/assunto |
| **Corte para cartão preto** | `570c` 17.4–19.3 s ("então vamo lá :)"), `c290` 16.1–26 s (títulos), `085f` 117 s | texto pequeno ou condensado sobre preto |
| **Corte para cartão "x tempo depois"** | `085f` 21.5–23.5 s, 65.1–66.4 s | cartão colorido texturizado com fonte display (padrão de "time skip") |
| **Thumbnail → vídeo (match cut)** | `eb9b` 0.3–2.9 s e repetido | a imagem da thumbnail ocupa o quadro e é substituída pelo vídeo real com o mesmo enquadramento (fade 0.3–0.5 s) |
| **Montagem acelerada** | `c290` 42.9–45.4 s | cortes a cada 0.1–0.3 s com blur, flashes e shake — compressão de tempo |

### 3.3 Efeitos visuais

| Efeito | Onde |
|---|---|
| **Motion blur** em todo movimento rápido | `17cc` 5.07, 6.87–7.3, 9.3 s; `570c` 23.6–24.3 s; `c290` 0.0–0.7 s |
| **Tinta monocromática vermelha** (ênfase dramática) | `17cc` 12.45 s (~0.3 s) |
| **Preto e branco** (flashback / ironia) | `085f` 16.4–21.5 s, 62.8–64.9 s |
| **Grade dia → noite** | `570c` 22.5–24.5 s (escurece, esfria, contraste) |
| **Glow em texto/luz** | `c290` 16.4–17.4 s (lens flare em preto → texto com glow que assenta); `eb9b` 22.2 s (handle com glow) ; CapCut "Glow 2" (`d54d`) |
| **Lens flare** | `c290` 16.4–16.9 s (dois pontos de luz que se fundem) |
| **Fisheye (lente esférica)** | `d54d` 1.6–4.4 s (personagem dentro de bolha) |
| **Fundo gradiente animado 90s / CRT** | `d54d` 4.6–11 s (gradiente arco-íris com ondas radiais) |
| **Texturas de fundo** | papel quadriculado (`17cc` 2.9–6.9 s), papel amassado (`c290` 47.7–51.9 s) |
| **Contador numérico animado** | `17cc` 7.7–9.3 s (número verde subindo 2015 → 49908 ao lado do rosto) |
| **Gráfico que se desenha** | `17cc` 10.4–12.0 s (histograma branco crescendo em linha) |
| **Infográfico com ícones** | `17cc` 2.9–4.2 s (engrenagem com conexões, entra grande e assenta) |
| **Linha de progresso / laser** | `570c` 13.4–15.6 s (linha vermelha com ponto percorrendo a tela) |
| **Stickers, emojis e recortes de meme** | `570c` 12.6 s, 13.9–15.5 s; `085f` 41–44 s, 51–52 s, 72–76 s, 79 s, 107 s; `c290` 19–22 s |
| **Picture-in-picture de reação** | `085f` 46–49 s (rosto de reação no canto) |
| **Stock footage como piada visual** | `085f` 100.3–101.7 s (nuvem de explosão), `c290` 21–22 s (explosão) |
| **Card de UI (banner)** | `c290` 46.2–47.3 s ("Completed Lobby!"), `085f` 55–57 s ("FIRST DELIVERY ACHIEVED"), `085f` 61–62 s ("PIZZA NUMBER ONE COMPLETED") |

### 3.4 Legendas e tipografia

| Estilo | Onde | Especificação |
|---|---|---|
| **Palavra-a-palavra (karaokê de troca)** | `17cc` 0.0–0.8 s, `570c` 0.0–3.0 s | 1 palavra por vez, centro do quadro / terço médio, sans bold branca, sombra/contorno preto; troca a cada ~0.2–0.4 s |
| **Palavra de ênfase** | `17cc` 0.4–0.7 s ("explicar" maior, entra com blur), 0.9–1.7 s ("+ RÁPIDO" com gradiente animado verde→ciano→azul→roxo→rosa + ícone desenhado) | escala ~1.3–1.6×, cor viva, animação de entrada |
| **Frase curta na base** | `c290` (todo o vídeo), `085f` (todo) | fonte condensada (estilo Oswald/Bebas), branca com contorno preto fino, base-centro, 1 linha |
| **Título bloco pesado** | `570c` 19.3–22.5 s ("USANDO XRAY" topo / "ATÉ SER BANIDO" base) | sans geométrica Black (estilo Poppins/Montserrat Black), branca, caixa alta, sombra |
| **Título condensado sobre preto** | `c290` 16.9–36 s ("PLAYING RESORT TYCOON 2", "PLEASE SUBSCRIBE", "I SPENT A LOT OF EFFORT FOR THIS") | condensada caixa alta branca, centralizada, entra com glow |
| **Digitação (typewriter)** | `c290` 0.0–2.0 s (@handle letra a letra) | ~0.1 s por caractere, com micro-zoom por letra |
| **Texto manuscrito/marcador** | `c290` 49–51 s ("MAIN HALL ???" em papel) | pop-in com bounce, um elemento por vez |
| **Rótulos de gameplay** | `085f` ("JOB 2: DELIVERY DRIVER", "PIZZA NUMBER ONE COMPLETED") | caixa alta, canto superior esquerdo, pequeno |

Regra observada: **legenda nunca cobre o rosto/sujeito** — fica no terço inferior do conteúdo ou no centro quando o sujeito está acima.

### 3.5 Áudio

| Medida | `17cc` | `570c` | `c290` | `085f` | `eb9b` | `d54d` |
|---|---|---|---|---|---|---|
| LUFS integrado | −15.3 | −14.8 | −18.4 | −20.1 | −20.0 | −19.9 |
| Pico (dBFS) | 0.0 | −0.03 | 0.0 | 0.0 | −0.03 | 0.0 |
| Onsets/s | 4.48 | 4.60 | 3.77 | 2.73 | 2.04 | 3.07 |
| Eventos visuais com som (±100 ms) | 86% | 90% | 88% | 57% | 55% | 0% |

- Voz sempre à frente, inteligível; música de fundo baixa e contínua.
- Densidade alta de onsets (3.8–4.6/s nos mais dinâmicos) = SFX frequentes (impactos, pops, whooshes) além da fala.
- **Defeito a NÃO copiar:** picos em 0 dBFS (clipping/limitação agressiva). Nosso padrão: −14 LUFS e true peak ≤ −1 dBTP.

### 3.6 Ritmo

- Planos-base longos (talking head / gameplay contínuo) **pontuados** por inserções a cada 2–4 s.
- Pausas da fala removidas (jump cuts) — `17cc` não tem silêncios > ~0.3 s na fala.
- Aceleração para montagem em momentos de "passagem de tempo" (`c290` 42.9–45.4 s).
- Respiro proposital antes do título: cartão preto + texto calmo (`570c` 17.4 s) antes do título forte (`570c` 19.3 s).

---

## 4. Ficha de cada referência

### `17cc4aa3` — Talking head "Antes/Depois" (a referência de maior acabamento)
- 0.0–0.8 s legendas palavra-a-palavra; "explicar" entra com blur e maior.
- 0.9–1.7 s "+ RÁPIDO" gradiente animado + ícone de relógio desenhado.
- 2.9 s corte para infográfico (engrenagem) em papel quadriculado, entra grande e assenta; 3.7–4.2 s whip pan até "REDES SOCIAIS" com linha desenhada; zoom-out.
- 5.4 s talking head volta com zoom-out desfocado partindo de close extremo.
- 6.7 s talking head em janela pequena no papel + legenda "criar o seu vídeo" → 6.9 s transição light leak magenta → tela cheia.
- 7.7–9.3 s contador verde subindo.
- 9.3–9.6 s transição fogo/rotação.
- 10.4–12.0 s gráfico de barras se desenhando.
- 12.45 s tinta vermelha de impacto (~0.3 s).
- Áudio: voz limpa e próxima, −15.3 LUFS, 86% de eventos com som.

### `570c6eb4` — Minecraft intro
- Legendas pequenas palavra-a-palavra no centro; badge de avatar pop-in (0.8 s).
- 8.8 s tela de "banido" → corte para gameplay; captura de UI (lista de servidores) sobreposta.
- 9.38 s punch-in ×3.3 em minério de diamante; linha laser vermelha percorrendo.
- 13.9 s emoji "joinha" pop-in.
- 17.4 s cartão preto "então vamo lá :)" (respiro).
- 19.3 s título "USANDO XRAY / ATÉ SER BANIDO".
- 22.6–24.0 s dissolve dia→noite com escurecimento + imagem de suspense surgindo em fade lento (setup de tensão/humor).

### `c290697e` — Roblox Resort Tycoon intro
- 0–2 s handle digitado com micro-zooms; 2.0–2.6 s dip to white.
- Logo do jogo com legenda; 5.0 s dissolve para gameplay; legenda condensada na base durante todo o vídeo.
- 7.7 s, 12.9 s zoom-through pelo logo com blur radial + branco.
- 13–16 s personagem 2D recortado sobre cenário + explosão stock.
- 16.4 s lens flare → "PLAYING RESORT TYCOON 2" com glow; cartões "PLEASE SUBSCRIBE" / "AND MAYBE EVEN LIKE" com "..." animado.
- 42.9–45.4 s montagem rápida (0.1–0.3 s por plano).
- 46.2 s banner de conquista → 47.4 s flash → papel amassado com "MAIN HALL ???" em pop-in.

### `085f5625` — "Day 1 of learning to edit" (meme edit, humor)
- Abre do branco; legenda-título fixa de 2 linhas (branca, sombra) durante todo o vídeo.
- Punch-ins em gags, shake em impactos, P&B para ironia, shrink-to-black, cartões "A FEW MOMENTS LATER"/"ONE HOUR LATER", reação em PiP, stickers, stock footage (explosão) como punchline, rótulos de objetivo ("JOB 2: DELIVERY DRIVER"), CTA final "LIKE AND SUBSCRIBE FOR PART 2".
- Áudio −20 LUFS; onde há whoosh, ele coincide com corte.

### `eb9bc8a5` — "melhores transições do YouTube"
- Cabeçalho fixo "pov: ..." (branco, bold, contorno).
- Mecânica: tela de resultado do YouTube → thumbnail ocupa o quadro → o vídeo real assume no mesmo enquadramento (match cut). Repetido 4×.
- 22.2 s handle com glow forte sobre preto.

### `d54d7a7d` — intro de personagem
- Fisheye com texto curvo "REZO THE BOZO" em volta.
- Flash branco → fundo gradiente arco-íris com ondas (90s Graphic CRT) + personagem recortado + texto manuscrito digitado.

---

## 5. O que NÃO copiar (propriedade de terceiros / defeitos)

- Encerramento animado do TikTok (logo + busca + @handle) — marca d'água da plataforma.
- Handles e marcas: `@kaiqueeditor`, `@ahzuul`, `@RAIMMMM`, `@monkkrz`, `@cortesmaatheus`, `kkbaeza`, `rezothebozo`.
- Interface do CapCut.
- Recortes de memes, personagens de terceiros, cartões de desenhos animados ("A few moments later" com arte original de série), logos de jogos — usar apenas **o padrão de linguagem** (ex.: cartão de passagem de tempo com arte própria).
- Picos de áudio em 0 dBFS e bitrate de 0.5 Mbps.

---

## 6. Tradução do estilo em regras de edição (aplicadas pelo sistema)

1. **Gancho ≤ 1 s:** texto ou evento visual antes de 1.0 s.
2. **Sincronia obrigatória:** todo corte/transição/pop recebe SFX alinhado em ±1 frame (meta ≥ 85%, referência 86–90%).
3. **Inserção a cada 2–4 s** em conteúdo de fala contínua (zoom de ênfase, texto de destaque, gráfico, corte de ângulo).
4. **Punch-in:** ×1.08–1.25 para ênfase de fala; ×1.5+ somente para revelar detalhe; 3–7 frames; com motion blur.
5. **Transição curta (2–15 frames)** por padrão; dissolve longo só em mudança de clima.
6. **Legendas:** 1–3 palavras por vez, branco + contorno preto, palavra-chave maior/colorida, nunca sobre o rosto.
7. **Cor:** grade base leve e consistente; cor estilizada só como pontuação narrativa (vermelho, P&B, noite).
8. **Remover pausas > 0.35 s** em fala (exceto pausas dramáticas marcadas).
9. **CTA no final** (texto, 1.5–3 s).
10. **Áudio:** voz à frente, música −18 a −24 dB abaixo da voz com ducking, −14 LUFS, true peak ≤ −1 dBTP.

---

## 7. Mapeamento referência → perfil de edição

| Perfil | Referências que fundamentam |
|---|---|
| ENTERTAINMENT | `17cc`, `eb9b` |
| GAMEPLAY | `570c`, `c290`, `085f` |
| SHORTS | todas (formato) |
| YOUTUBE | `c290` (estrutura de intro de vídeo longo: gancho → título → CTA → conteúdo) |
| HUMOR (dentro de ENTERTAINMENT/GAMEPLAY) | `085f` |
| ANIMATION 2D/3D | `d54d` (personagem, fisheye, gradientes, motion graphics) |
| HORROR | `570c` 22.6–34 s (dia→noite, imagem surgindo em fade lento) — único trecho de tensão; o perfil HORROR estende esse padrão com convenções padrão do gênero e isso está sinalizado como **extensão**, não como referência |
| CINEMATIC / DOCUMENTARY | **não há referência direta** nos vídeos enviados; os perfis existem por pedido do projeto e seguem convenções profissionais, sinalizadas como extensão |

## 8. Padrão mínimo de qualidade (melhor que as referências)

| Item | Referências | Nosso padrão |
|---|---|---|
| Resolução | 576×1024 | nativa da fonte, até 1080×1920 / 2160p sem upscale artificial |
| Bitrate vídeo | 0.4–0.7 Mbps | CRF 16–18 H.264 high / CRF 20–22 H.265 (≈ 8–20 Mbps em 1080p) |
| Áudio | 128 kbps, picos 0 dBFS | AAC 320 kbps 48 kHz, −14 LUFS, TP ≤ −1 dBTP |
| Sincronia SFX | 86–90% | ≥ 95% (alinhado por código ao frame) |

## 9. Exportação
Ver `CONFIG/export_presets.yaml`.
