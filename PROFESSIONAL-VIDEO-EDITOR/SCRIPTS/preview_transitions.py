#!/usr/bin/env python3
"""Render a preview (A -> B) of every transition, to TRANSITIONS/previews/ (mp4 per transition + contact sheet).

Cut-point transitions (fx.TRANSITIONS) are driven exactly as the render engine does: per-frame camera
step + pixel post-effects, with sub-frame motion blur when the step asks for it. Overlap transitions
(FFmpeg xfade, listed in TRANSITIONS/catalog.yaml) are rendered with FFmpeg.
  .venv/bin/python SCRIPTS/preview_transitions.py            # all
  .venv/bin/python SCRIPTS/preview_transitions.py whip_left burn fade
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pve.render import fx  # noqa: E402
from pve.util import FONTS, TRANSITIONS_DIR, load_yaml  # noqa: E402

W, H, FPS = 640, 360, 30
OUT = TRANSITIONS_DIR / "previews"


def card(letter: str, c1, c2, seed: int) -> np.ndarray:
    """Test card with gradient, grid and detail so motion/blur are visible."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (x / W * 0.7 + y / H * 0.3)[..., None]
    img = (np.array(c1, np.float32) * (1 - t) + np.array(c2, np.float32) * t)
    img[(x.astype(int) % 40 < 2) | (y.astype(int) % 40 < 2)] *= 0.55
    rng = np.random.default_rng(seed)
    for _ in range(14):
        cx, cy, r = rng.integers(0, W), rng.integers(0, H), rng.integers(8, 30)
        cv2.circle(img, (int(cx), int(cy)), int(r), (255, 255, 255), 2, cv2.LINE_AA)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(FONTS / "Montserrat-Black.ttf"), 190)
    d.text((W / 2, H / 2), letter, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    return np.array(im)                               # RGB, like the render engine


def cut_point(name: str, frames: int, A: np.ndarray, B: np.ndarray, pad: int = 8) -> list[np.ndarray]:
    I3 = np.eye(3)
    half = frames / 2 / FPS
    t_cut = (pad + frames / 2) / FPS
    out = []

    def step_at(t):
        side = "A" if t < t_cut else "B"
        if not (t_cut - half <= t < t_cut + half):
            return side, fx.TStep()
        p = (t - (t_cut - half)) / half if side == "A" else (t - t_cut) / half
        return side, fx.TRANSITIONS[name](side, float(np.clip(p, 0, 1)), W, H, 11)

    for i in range(frames + 2 * pad):
        t = i / FPS
        side, st = step_at(t)
        src = A if side == "A" else B
        cam = fx.Cam(scale=st.cam.scale, tx=st.cam.tx, ty=st.cam.ty, rot=st.cam.rot)
        if st.blur:
            _, prev = step_at(t - 1 / FPS)
            c0 = fx.Cam(scale=prev.cam.scale, tx=prev.cam.tx, ty=prev.cam.ty, rot=prev.cam.rot)
            dist = fx.cam_distance(c0, cam, W, H) * 0.5          # 180° shutter, like the engine
            img = fx.render_motion_blur(src, I3, c0.lerp(cam, 0.5), cam, W, H, samples=fx.blur_samples(dist)) \
                if dist > 3 else fx.render_cam(src, I3, cam, W, H)
        else:
            img = fx.render_cam(src, I3, cam, W, H)
        for fn, kw in st.post:
            img = fn(img, **kw)
        out.append(np.clip(img, 0, 255).astype(np.uint8))
    return out


def write(frames: list[np.ndarray], path: Path) -> None:
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(path)],
                         stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(f.tobytes())
    p.stdin.close()
    p.wait()


def xfade(name: str, dur: float, a_png: Path, b_png: Path, path: Path) -> None:
    pre = 8 / FPS
    fc = (f"[0:v]loop=-1:1,trim=duration={pre + dur:.3f},fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[a];"
          f"[1:v]loop=-1:1,trim=duration={dur + pre:.3f},fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[b];"
          f"[a][b]xfade=transition={name}:duration={dur:.3f}:offset={pre:.3f}[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a_png), "-i", str(b_png), "-filter_complex", fc, "-map", "[v]",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(path)], check=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cat = load_yaml(TRANSITIONS_DIR / "catalog.yaml")
    want = set(sys.argv[1:])
    A = card("A", (30, 110, 40), (30, 160, 200), 1)     # RGB
    B = card("B", (160, 30, 120), (255, 120, 40), 2)
    a_png, b_png = OUT / "_A.png", OUT / "_B.png"
    cv2.imwrite(str(a_png), cv2.cvtColor(A, cv2.COLOR_RGB2BGR))
    cv2.imwrite(str(b_png), cv2.cvtColor(B, cv2.COLOR_RGB2BGR))
    made = []
    for name, spec in cat["cut_point"].items():
        if want and name not in want:
            continue
        if name not in fx.TRANSITIONS:
            print(f"!! {name}: no implementation in fx.TRANSITIONS")
            continue
        write(cut_point(name, spec.get("frames", 8), A, B), OUT / f"{name}.mp4")
        made.append(name)
    for name, spec in cat["overlap"].items():
        if want and name not in want:
            continue
        xfade(name, spec.get("duration", 0.5), a_png, b_png, OUT / f"{name}.mp4")
        made.append(name)
    # contact sheet: one row per transition, 10 frames sampled over the clip
    rows = []
    for name in made:
        cap = cv2.VideoCapture(str(OUT / f"{name}.mp4"))
        fr = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            fr.append(cv2.resize(f, (160, 90)))
        idx = np.linspace(4, len(fr) - 5, 10).astype(int)
        row = np.hstack([fr[i] for i in idx])
        lab = np.zeros((90, 130, 3), np.uint8)
        cv2.putText(lab, name, (4, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        rows.append(np.hstack([lab, row]))
    if rows:
        cv2.imwrite(str(OUT / "_sheet.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"{len(made)} previews -> {OUT}")


if __name__ == "__main__":
    main()
