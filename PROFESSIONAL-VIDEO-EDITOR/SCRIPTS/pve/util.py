"""Shared helpers: paths, subprocess, logging, YAML loading."""
from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]  # PROFESSIONAL-VIDEO-EDITOR/
CONFIG = ROOT / "CONFIG"
PRESETS = ROOT / "PRESETS"
FONTS = ROOT / "FONTS"
SFX_DIR = ROOT / "SOUND_EFFECTS"
MUSIC_DIR = ROOT / "MUSIC"
OVERLAYS = ROOT / "OVERLAYS"
TRANSITIONS_DIR = ROOT / "TRANSITIONS"
EFFECTS_DIR = ROOT / "EFFECTS"
TEMPLATES = ROOT / "TEMPLATES"
PROJECTS = ROOT / "PROJECTS"
EXPORTS = ROOT / "EXPORTS"
CACHE = ROOT / "CACHE"
ASSETS = ROOT / "ASSETS"

os.environ.setdefault("HF_HOME", str(CACHE / "huggingface"))
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # Xet CDN is not reachable from every network
os.environ.setdefault("NUMBA_CACHE_DIR", str(CACHE / "numba"))

_T0 = time.time()


def log(msg: str) -> None:
    print(f"[pve {time.time() - _T0:7.1f}s] {msg}", file=sys.stderr, flush=True)


def run(cmd: list[str], quiet: bool = True, check: bool = True) -> subprocess.CompletedProcess:
    if not quiet:
        log("$ " + " ".join(shlex.quote(c) for c in cmd))
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(cmd[:6])}...\n{p.stderr[-3000:]}")
    return p


def ffmpeg(*args: str, quiet: bool = True) -> subprocess.CompletedProcess:
    return run(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", *args], quiet=quiet)


def load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def file_hash(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha1()
    st = path.stat()
    h.update(f"{st.st_size}:{int(st.st_mtime)}".encode())
    with open(path, "rb") as f:
        h.update(f.read(chunk))
    return h.hexdigest()[:16]


def save_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=_jsonable)


def _jsonable(o):
    import numpy as np
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def ease(name: str, t: float) -> float:
    """Easing curves used across zooms/transitions (t in 0..1)."""
    t = min(1.0, max(0.0, t))
    if name == "linear":
        return t
    if name == "in":  # cubic in
        return t ** 3
    if name == "out":  # cubic out
        return 1 - (1 - t) ** 3
    if name == "inout":
        return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
    if name == "expo_out":
        return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)
    if name == "expo_in":
        return 0.0 if t <= 0 else 2 ** (10 * t - 10)
    if name == "back_out":  # slight overshoot (pop)
        c1, c3 = 1.70158, 2.70158
        return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2
    if name == "elastic_out":
        import math
        if t in (0, 1):
            return t
        return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1
    return t
