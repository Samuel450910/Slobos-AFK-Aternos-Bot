"""Visual analysis on a low-res sampled stream.

Measures per sample: brightness, saturation, motion, scene cuts, face boxes, HUD/static overlay,
flat-colour (cartoon) score. Produces a smoothed subject track used for reframing and caption placement.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

from ..util import ASSETS, log

SAMPLE_FPS = 6
SAMPLE_W = 384

_net = None


def _face_net():
    global _net
    if _net is None:
        m = ASSETS / "models"
        _net = cv2.dnn.readNetFromCaffe(str(m / "deploy.prototxt"), str(m / "res10_300x300_ssd_iter_140000.caffemodel"))
    return _net


def detect_faces(bgr: np.ndarray, conf: float = 0.6) -> list[tuple[float, float, float, float, float]]:
    """Return faces as normalized (x, y, w, h, confidence)."""
    h, w = bgr.shape[:2]
    blob = cv2.dnn.blobFromImage(cv2.resize(bgr, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0))
    net = _face_net()
    net.setInput(blob)
    det = net.forward()[0, 0]
    out = []
    for d in det:
        c = float(d[2])
        if c < conf:
            continue
        x0, y0, x1, y1 = [float(v) for v in np.clip(d[3:7], 0, 1)]
        if x1 - x0 < 0.02 or y1 - y0 < 0.02:
            continue
        out.append((x0, y0, x1 - x0, y1 - y0, c))
    return sorted(out, key=lambda f: -f[2] * f[3])


def iter_frames(path: Path, fps: float = SAMPLE_FPS, width: int = SAMPLE_W, start: float = 0, dur: float | None = None):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(path)]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vf", f"fps={fps},scale={width}:-2:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip().split(",")
    sw, sh = int(probe[0]), int(probe[1])
    h = int(round(width * sh / sw / 2) * 2)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = width * h * 3
    i = 0
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield start + i / fps, np.frombuffer(buf, np.uint8).reshape(h, width, 3)
        i += 1
    p.wait()


def analyze(path: Path) -> dict:
    log("video: sampling frames")
    rows, faces, prev_g, prev_hist = [], [], None, None
    stack = []
    for t, f in iter_frames(path):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        r = {"t": round(t, 3), "lum": float(g.mean()), "sat": float(hsv[..., 1].mean()),
             "sharp": float(cv2.Laplacian(g, cv2.CV_32F).var())}
        r["motion"] = float(cv2.absdiff(g, prev_g).mean()) if prev_g is not None else 0.0
        r["hist_d"] = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA)) if prev_hist is not None else 0.0
        # flat-colour score: share of pixels in low-texture regions with saturated colour (cartoon/animation cue)
        lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(g, (3, 3), 0), cv2.CV_32F))
        r["flat"] = float(((lap < 2) & (hsv[..., 1] > 60)).mean())
        fc = detect_faces(f) if len(rows) % 2 == 0 else (faces[-1]["faces"] if faces else [])
        faces.append({"t": r["t"], "faces": fc})
        if len(rows) % 3 == 0 and len(stack) < 120:
            stack.append(g)
        rows.append(r)
        prev_g, prev_hist = g, hist
    if not rows:
        raise RuntimeError("no video frames decoded")
    # scene cuts: histogram distance spikes
    hd = np.array([r["hist_d"] for r in rows])
    thr = max(0.35, float(np.mean(hd) + 3 * np.std(hd)))
    cuts = [rows[i]["t"] for i in range(1, len(rows)) if hd[i] > thr]
    # HUD/static overlay: pixels that never change while the frame overall moves
    hud = 0.0
    if len(stack) > 8:
        st = np.std(np.stack(stack).astype(np.float32), axis=0)
        moving = float((st > 12).mean())
        static = st < 3
        h, w = static.shape
        border = np.zeros_like(static)
        border[: h // 6] = True
        border[-h // 6:] = True
        border[:, : w // 8] = True
        border[:, -w // 8:] = True
        hud = float((static & border).mean() / border.mean()) if moving > 0.25 else 0.0
    face_ratio = float(np.mean([1.0 if f["faces"] else 0.0 for f in faces]))
    face_sizes = [f["faces"][0][2] for f in faces if f["faces"]]
    res = {
        "sample_fps": SAMPLE_FPS, "samples": rows, "faces": faces, "cuts": cuts,
        "summary": {
            "lum_mean": float(np.mean([r["lum"] for r in rows])),
            "dark_ratio": float(np.mean([r["lum"] < 50 for r in rows])),
            "sat_mean": float(np.mean([r["sat"] for r in rows])),
            "motion_mean": float(np.mean([r["motion"] for r in rows])),
            "flat_mean": float(np.mean([r["flat"] for r in rows])),
            "face_ratio": face_ratio,
            "face_size_mean": float(np.mean(face_sizes)) if face_sizes else 0.0,
            "hud_score": hud,
            "cuts_per_min": len(cuts) / max(1e-6, rows[-1]["t"] / 60),
            "sharp_mean": float(np.mean([r["sharp"] for r in rows])),
        },
    }
    res["subject_track"] = subject_track(faces)
    s = res["summary"]
    log(f"video: faces {s['face_ratio']:.0%}, hud {s['hud_score']:.2f}, flat {s['flat_mean']:.2f}, cuts/min {s['cuts_per_min']:.1f}")
    return res


def subject_track(faces: list[dict], smooth_s: float = 0.8) -> list[dict]:
    """Smoothed subject centre (normalized) over time; falls back to frame centre."""
    if not faces:
        return []
    t = np.array([f["t"] for f in faces])
    cx = np.full(len(t), np.nan)
    cy = np.full(len(t), np.nan)
    sz = np.full(len(t), np.nan)
    for i, f in enumerate(faces):
        if f["faces"]:
            x, y, w, h, _ = f["faces"][0]
            cx[i], cy[i], sz[i] = x + w / 2, y + h / 2, h
    valid = ~np.isnan(cx)
    if valid.sum() == 0:
        return [{"t": float(tt), "cx": 0.5, "cy": 0.45, "size": 0.0, "face": False} for tt in t]
    for arr, default in ((cx, 0.5), (cy, 0.45), (sz, 0.0)):
        idx = np.where(~np.isnan(arr))[0]
        arr[:] = np.interp(np.arange(len(arr)), idx, arr[idx]) if len(idx) else default
    k = max(1, int(smooth_s * SAMPLE_FPS))
    ker = np.ones(k) / k
    pad = lambda a: np.convolve(np.pad(a, (k, k), mode="edge"), ker, mode="same")[k:-k]
    cx, cy, sz = pad(cx), pad(cy), pad(sz)
    return [{"t": float(t[i]), "cx": float(cx[i]), "cy": float(cy[i]), "size": float(sz[i]), "face": bool(valid[i])}
            for i in range(len(t))]
