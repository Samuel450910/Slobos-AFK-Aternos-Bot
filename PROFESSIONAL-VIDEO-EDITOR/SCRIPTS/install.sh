#!/usr/bin/env bash
# PROFESSIONAL-VIDEO-EDITOR — reproducible install (Linux x86_64, Ubuntu/Debian).
# Idempotent: skips what is already installed. Every download is checksum-verified.
#
#   bash SCRIPTS/install.sh                 # everything
#   bash SCRIPTS/install.sh --no-blender    # skip Blender (3D titles via Blender unavailable; Remotion Title3D still works)
#   bash SCRIPTS/install.sh --no-remotion   # skip Node/Remotion motion templates
#   bash SCRIPTS/install.sh --whisper small # pre-download a faster-whisper model (tiny/base/small/medium/large-v3-turbo)
#
# Requires: python3.13 (python3 >= 3.11 works), ffmpeg/ffprobe >= 6 with libass + libx264 + libx265,
# node >= 20 (for Remotion), sudo/root only for the apt libraries Blender needs.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
BLENDER=1; REMOTION=1; WHISPER=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --no-blender) BLENDER=0 ;;
    --no-remotion) REMOTION=0 ;;
    --whisper) WHISPER="$2"; shift ;;
    *) echo "opção desconhecida: $1"; exit 2 ;;
  esac
  shift
done
say() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
SUDO=""; [[ $EUID -ne 0 ]] && command -v sudo >/dev/null && SUDO="sudo"

say "Verificando ferramentas do sistema"
for t in ffmpeg ffprobe; do command -v $t >/dev/null || { echo "FALTA: $t (apt-get install ffmpeg)"; exit 1; }; done
FILTERS=$(ffmpeg -hide_banner -filters 2>/dev/null); ENCODERS=$(ffmpeg -hide_banner -encoders 2>/dev/null)
[[ "$FILTERS" == *" subtitles "* ]] || { echo "ffmpeg sem libass (filtro subtitles)"; exit 1; }
[[ "$ENCODERS" == *libx264* ]] || { echo "ffmpeg sem libx264"; exit 1; }
[[ "$ENCODERS" == *libx265* ]] || echo "AVISO: ffmpeg sem libx265 — presets 4K (H.265) indisponíveis"
PY=$(command -v python3.13 || command -v python3)
echo "python: $($PY --version)  ffmpeg: $(ffmpeg -version | head -1 | cut -d' ' -f3)"

say "Python venv + dependências travadas (CONFIG/requirements.lock.txt)"
[[ -d .venv ]] || $PY -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r CONFIG/requirements.lock.txt
.venv/bin/pip check

say "Modelo de detecção de rosto (OpenCV DNN res10, BSD/Apache)"
mkdir -p ASSETS/models
fetch() {  # url dest sha256
  if [[ -f "$2" ]] && echo "$3  $2" | sha256sum -c --quiet 2>/dev/null; then echo "ok: $2"; return; fi
  curl -fsSL --retry 3 -o "$2.part" "$1"
  echo "$3  $2.part" | sha256sum -c --quiet && mv "$2.part" "$2" && echo "baixado: $2"
}
fetch https://raw.githubusercontent.com/opencv/opencv/4.x/samples/dnn/face_detector/deploy.prototxt \
      ASSETS/models/deploy.prototxt dcd661dc48fc9de0a341db1f666a2164ea63a67265c7f779bc12d6b3f2fa67e9
fetch https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel \
      ASSETS/models/res10_300x300_ssd_iter_140000.caffemodel 2a56a11a57a4a295956b0660b4a3d76bbdca2206c4961cea8efe7d95c7cb2f2d

say "Fontes (OFL) — já versionadas em FONTS/"
ls FONTS/*.ttf | wc -l

say "Biblioteca de assets procedurais (SFX, trilhas, LUTs, texturas, overlays — CC0, gerados aqui)"
.venv/bin/python SCRIPTS/build_assets.py

if [[ $REMOTION == 1 ]]; then
  say "Remotion + GSAP + Three.js (TEMPLATES/remotion)"
  if command -v node >/dev/null && [[ $(node -p 'process.versions.node.split(".")[0]') -ge 20 ]]; then
    (cd TEMPLATES/remotion && npm ci --no-audit --no-fund --loglevel=error)
    ln -sfn ../../../FONTS TEMPLATES/remotion/public/fonts
    if [[ -z "${PVE_CHROME:-}" && ! -e /opt/pw-browsers/chromium_headless_shell && ! -e /opt/pw-browsers/chromium ]]; then
      echo "AVISO: nenhum Chromium encontrado em /opt/pw-browsers. Defina PVE_CHROME=/caminho/do/chrome" \
           "ou deixe o Remotion baixar o headless shell dele (npx remotion browser ensure)."
    fi
  else
    echo "Node >= 20 não encontrado — templates Remotion desativados (o resto funciona)."
  fi
fi

if [[ $BLENDER == 1 ]]; then
  say "Blender 5.2.6 LTS (GPL) em /opt"
  if ! command -v blender >/dev/null; then
    $SUDO apt-get install -y -qq libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 libegl1 >/dev/null
    B=blender-5.2.6-linux-x64
    tmp=$(mktemp -d)
    curl -fsSL --retry 3 -o "$tmp/$B.tar.xz" "https://download.blender.org/release/Blender5.2/$B.tar.xz"
    curl -fsSL --retry 3 -o "$tmp/sums" "https://download.blender.org/release/Blender5.2/blender-5.2.6.sha256"
    (cd "$tmp" && grep " $B.tar.xz\$" sums | sha256sum -c -)
    $SUDO tar -xJf "$tmp/$B.tar.xz" -C /opt
    $SUDO ln -sfn /opt/$B /opt/blender
    $SUDO ln -sfn /opt/blender/blender /usr/local/bin/blender
    rm -rf "$tmp"
  fi
  blender --version | head -1
fi

if [[ -n "$WHISPER" ]]; then
  say "Modelo faster-whisper '$WHISPER' (MIT) -> CACHE/huggingface"
  HF_HOME="$ROOT/CACHE/huggingface" HF_HUB_DISABLE_XET=1 .venv/bin/python -c \
    "from faster_whisper import WhisperModel; WhisperModel('$WHISPER', device='cpu', compute_type='int8'); print('ok')"
fi

say "Pronto. Teste: .venv/bin/python SCRIPTS/edit.py <video.mp4> --plan-only"
