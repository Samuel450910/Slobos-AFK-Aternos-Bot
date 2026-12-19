#!/usr/bin/env python3
"""3D title rendered in Blender (real extrusion/bevel) -> ProRes 4444 .mov with alpha (or a .png still).

  .venv/bin/python SCRIPTS/title3d.py "EPISÓDIO 1" EXPORTS/ep1.mov --canvas 1920x1080 --seconds 2.5 --style gold
  .venv/bin/python SCRIPTS/title3d.py "O FIM" CACHE/fim.png --style chrome --font FONTS/BebasNeue-Regular.ttf
Use it in an edit: add to plan.json -> motion_overlays: {"file": "<mov>", "s": .., "e": .., "w": 1, "x": 0.5, "y": 0}
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text")
    ap.add_argument("out", type=Path)
    ap.add_argument("--font", type=Path, default=ROOT / "FONTS" / "Anton-Regular.ttf")
    ap.add_argument("--canvas", default="1920x1080")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--seconds", type=float, default=2.5)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--style", default="gold", choices=["gold", "chrome", "neon", "plastic"])
    ap.add_argument("--color")
    a = ap.parse_args()
    blender = shutil.which("blender")
    if not blender:
        sys.exit("Blender não encontrado (veja INSTALL.md)")
    w, h = (int(v) for v in a.canvas.lower().split("x"))
    still = a.out.suffix.lower() == ".png"
    frames = 1 if still else max(2, round(a.seconds * a.fps))
    with tempfile.TemporaryDirectory(prefix="pve_t3d_") as td:
        cmd = [blender, "-b", "--factory-startup", "-P", str(ROOT / "SCRIPTS" / "blender" / "title3d.py"), "--",
               "--text", a.text, "--font", str(a.font.resolve()), "--out", td, "--w", str(w), "--h", str(h),
               "--fps", str(a.fps), "--frames", str(frames), "--samples", str(a.samples), "--style", a.style]
        if a.color:
            cmd += ["--color", a.color]
        if still:  # render only the settled pose: last frame of a normal-length animation
            cmd[cmd.index("--frames") + 1] = str(max(2, round(a.seconds * a.fps)))
            cmd.append("--still")
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0 or "TITLE3D_DONE" not in p.stdout:
            sys.exit(f"Blender falhou:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
        pngs = sorted(Path(td).glob("f_*.png"))
        a.out.parent.mkdir(parents=True, exist_ok=True)
        if still:
            shutil.copy(pngs[-1], a.out)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(a.fps), "-i", str(Path(td) / "f_%04d.png"),
                            "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0",
                            str(a.out)], check=True)
    print(a.out)


if __name__ == "__main__":
    main()
