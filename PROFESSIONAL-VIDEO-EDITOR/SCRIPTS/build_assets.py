#!/usr/bin/env python3
"""Generate the original (CC0) asset library: SFX, music beds, LUTs, textures, overlay clips.

  python SCRIPTS/build_assets.py            # everything
  python SCRIPTS/build_assets.py --only sfx
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import soundfile as sf  # noqa: E402

from pve.assets import music_beds, sfx_synth, visual  # noqa: E402
from pve.util import MUSIC_DIR, ROOT, SFX_DIR, log, save_json  # noqa: E402


def build_sfx():
    lib = {}
    for name, (fn, cat, purpose, gain) in sfx_synth.LIBRARY.items():
        y, peak = fn()
        d = SFX_DIR / cat
        d.mkdir(parents=True, exist_ok=True)
        sf.write(d / f"{name}.wav", y, sfx_synth.SR, subtype="PCM_24")
        lib[name] = {"file": f"{cat}/{name}.wav", "category": cat, "peak": round(float(peak), 4), "gain_db": gain,
                     "duration": round(len(y) / sfx_synth.SR, 3), "purpose": purpose, "license": "CC0 — gerado proceduralmente pelo PVE"}
    save_json(lib, SFX_DIR / "library.json")
    log(f"sfx: {len(lib)} effects")


def build_music():
    d = MUSIC_DIR / "beds"
    d.mkdir(parents=True, exist_ok=True)
    meta = {}
    for name, (fn, desc) in music_beds.BEDS.items():
        y = fn()
        sf.write(d / f"{name}.wav", y, sfx_synth.SR, subtype="PCM_24")
        meta[name] = {"file": f"beds/{name}.wav", "description": desc, "license": "CC0 — gerado proceduralmente pelo PVE"}
    save_json(meta, MUSIC_DIR / "beds" / "library.json")
    log(f"music beds: {list(meta)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["sfx", "music", "visual"])
    a = ap.parse_args()
    if a.only in (None, "sfx"):
        build_sfx()
    if a.only in (None, "music"):
        build_music()
    if a.only in (None, "visual"):
        log(f"visual: {visual.build(ROOT)}")


if __name__ == "__main__":
    main()
