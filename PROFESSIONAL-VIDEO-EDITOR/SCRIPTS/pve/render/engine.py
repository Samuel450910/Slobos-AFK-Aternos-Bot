"""Frame renderer: reframing + camera moves + motion blur + transitions + pixel FX.

Reads the assembled video (source resolution), writes the canvas-resolution FX intermediate.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

from ..util import ease, log
from . import fx

SHUTTER = 0.5  # 180° shutter: blur spans half a frame interval


class Geometry:
    """Source->canvas mapping (reframe) for a given subject position."""

    def __init__(self, plan: dict):
        self.sw, self.sh = plan["src"]["w"], plan["src"]["h"]
        self.W, self.H = plan["canvas"]["w"], plan["canvas"]["h"]
        self.mode = plan["reframe"]
        self.track = plan.get("subject_track") or []
        self._tt = np.array([p["t"] for p in self.track]) if self.track else None
        ca, sa = self.W / self.H, self.sw / self.sh
        if self.mode in ("fit_blur", "fit_black"):
            self.k = min(self.W / self.sw, self.H / self.sh)
            ch = self.sh * self.k
            vertical_canvas = self.H > self.W
            self.content_cy = 0.45 if vertical_canvas and ch < self.H * 0.8 else 0.5
        elif self.mode in ("face_track", "center_crop"):
            self.k = max(self.W / self.sw, self.H / self.sh)
        else:  # none: stretch-free scale to canvas (aspects match)
            self.k = min(self.W / self.sw, self.H / self.sh)
        self.wider = sa > ca

    def subject(self, t_src: float) -> tuple[float, float, float]:
        if self._tt is None or not len(self._tt):
            return 0.5, 0.42, 0.0
        i = int(np.clip(np.searchsorted(self._tt, t_src), 0, len(self._tt) - 1))
        p = self.track[i]
        return p["cx"], p["cy"], p["size"]

    def base(self, t_src: float) -> np.ndarray:
        """3x3 source->canvas matrix."""
        k, W, H = self.k, self.W, self.H
        if self.mode == "face_track":
            cx, cy, _ = self.subject(t_src)
            if self.wider:
                x0 = np.clip(cx * self.sw * k - W / 2, 0, self.sw * k - W)
                y0 = (self.sh * k - H) / 2
            else:
                x0 = (self.sw * k - W) / 2
                y0 = np.clip(cy * self.sh * k - H * 0.4, 0, self.sh * k - H)
            return np.array([[k, 0, -x0], [0, k, -y0], [0, 0, 1]], np.float64)
        if self.mode == "center_crop":
            return np.array([[k, 0, (W - self.sw * k) / 2], [0, k, (H - self.sh * k) / 2], [0, 0, 1]], np.float64)
        cyf = self.content_cy if self.mode in ("fit_blur", "fit_black") else 0.5
        return np.array([[k, 0, (W - self.sw * k) / 2], [0, k, H * cyf - self.sh * k / 2], [0, 0, 1]], np.float64)

    def content_box(self) -> tuple[float, float, float, float]:
        """Normalized canvas box where the source picture sits (fit modes) — used for caption placement."""
        if self.mode in ("fit_blur", "fit_black"):
            w, h = self.sw * self.k / self.W, self.sh * self.k / self.H
            return (0.5 - w / 2, self.content_cy - h / 2, w, h)
        return (0, 0, 1, 1)

    def face_canvas(self, t_src: float) -> tuple[float, float, float, float] | None:
        """Approximate face box on canvas (normalized), or None."""
        if not self.track:
            return None
        i = int(np.clip(np.searchsorted(self._tt, t_src), 0, len(self._tt) - 1))
        p = self.track[i]
        if p["size"] <= 0:
            return None
        B = self.base(t_src)
        fx_, fy_ = p["cx"] * self.sw, p["cy"] * self.sh
        h = p["size"] * self.sh * B[1, 1]
        x, y = B[0, 0] * fx_ + B[0, 2], B[1, 1] * fy_ + B[1, 2]
        return ((x - h * 0.4) / self.W, (y - h * 0.6) / self.H, h * 0.8 / self.W, h * 1.3 / self.H)


class Renderer:
    def __init__(self, plan: dict):
        self.p = plan
        self.fps = plan["fps"]
        self.g = Geometry(plan)
        self.W, self.H = self.g.W, self.g.H
        self.segs = plan["segments"]
        self.ev = plan["events"]
        self.trans = [e for e in self.ev if e["type"] == "transition"]
        self.zooms = [e for e in self.ev if e["type"] == "zoom"]
        self.shakes = [e for e in self.ev if e["type"] == "shake"]
        self.pix = [e for e in self.ev if e["type"] in ("tint", "bw", "glow", "chromatic", "night", "flare", "leak", "flash")]

    # --- timeline helpers
    def seg_at(self, t):
        g = self.segs[0]
        for x in self.segs:
            if x["out_s"] <= t + 1e-9:
                g = x
        return g

    def src_time(self, t):
        g = self.seg_at(t)
        return g["src_s"] + (t - g["out_s"])

    # --- camera
    def cam_at(self, t: float, ref_t: float) -> tuple[fx.Cam, list, bool]:
        W, H = self.W, self.H
        g = self.seg_at(ref_t)
        seg_len = max(1e-3, g["out_e"] - g["out_s"])
        prog = np.clip((t - g["out_s"]) / seg_len, 0, 1)
        scale = g.get("base_scale", 1.0) * (1 + g.get("drift", 0.0) * ease("inout", prog))
        cx, cy = 0.5, 0.45
        if self.g.mode == "face_track":
            fb = self.g.face_canvas(self.src_time(ref_t))
            if fb:
                cx, cy = fb[0] + fb[2] / 2, fb[1] + fb[3] / 2
        elif self.g.mode in ("fit_blur", "fit_black"):
            cy = self.g.content_cy
        blur = False
        for z in self.zooms:
            s0 = z["s"]
            t1, t2 = s0 + z["fin"], s0 + z["fin"] + z["hold"]
            t3 = t2 + z["fout"]
            if not (s0 <= t <= t3):
                continue
            if t < t1:
                k = ease("expo_out", (t - s0) / max(1e-6, z["fin"]))
            elif t < t2:
                k = 1.0
            else:
                k = 1 - ease("inout", (t - t2) / max(1e-6, z["fout"]))
            scale *= 1 + (z["scale"] - 1) * k
            blur = blur or z.get("blur", True)
        cam = fx.Cam(scale=scale, cx=cx, cy=cy)
        for s in self.shakes:
            if s["s"] <= t <= s["e"]:
                pr = (t - s["s"]) / max(1e-6, s["e"] - s["s"])
                dx, dy, r = fx.shake_offset(t, s["seed"], s["intensity"] * W / 1080, pr)
                cam.tx += dx
                cam.ty += dy
                cam.rot += r
                cam.scale *= 1.03  # hide borders while shaking
                blur = True
        post = []
        for tr in self.trans:
            half = tr["frames"] / 2 / self.fps
            if tr["t"] - half <= ref_t < tr["t"] + half:
                side = "A" if ref_t < tr["t"] else "B"
                p = (t - (tr["t"] - half)) / half if side == "A" else (t - tr["t"]) / half
                step = fx.TRANSITIONS[tr["name"]](side, float(np.clip(p, 0, 1)), W, H, tr.get("seed", 0))
                cam.scale *= step.cam.scale
                cam.tx += step.cam.tx
                cam.ty += step.cam.ty
                cam.rot += step.cam.rot
                post += step.post
                blur = blur or step.blur
        if self.g.mode in ("fit_blur", "fit_black"):
            cam.border = cv2.BORDER_CONSTANT
        return cam, post, blur

    # --- background for fit_blur
    def background(self, src: np.ndarray) -> np.ndarray:
        W, H = self.W, self.H
        if self.g.mode == "fit_black":
            return np.zeros((H, W, 3), np.uint8)
        sh, sw = src.shape[:2]
        k = max(W / sw, H / sh)
        small = cv2.resize(src, (max(8, int(sw * k / 12)), max(8, int(sh * k / 12))), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), 3.5)
        big = cv2.resize(small, (int(sw * k), int(sh * k)), interpolation=cv2.INTER_LINEAR)
        y0, x0 = (big.shape[0] - H) // 2, (big.shape[1] - W) // 2
        return (big[y0:y0 + H, x0:x0 + W].astype(np.float32) * 0.55).astype(np.uint8)

    def frame(self, src: np.ndarray, i: int) -> np.ndarray:
        t = i / self.fps
        W, H = self.W, self.H
        B = self.g.base(self.src_time(t))
        cam, post, blur = self.cam_at(t, t)
        dt = SHUTTER / self.fps / 2
        fit = self.g.mode in ("fit_blur", "fit_black")
        if blur:
            ca, _, _ = self.cam_at(t - dt, t)
            cb, _, _ = self.cam_at(t + dt, t)
            dist = fx.cam_distance(ca, cb, W, H)
        else:
            dist = 0
        def draw(c_a, c_b=None, n=1):
            if c_b is None:
                return fx.render_cam(src, B, c_a, W, H)
            return fx.render_motion_blur(src, B, c_a, c_b, W, H, samples=n)
        if dist > 3:
            n = fx.blur_samples(dist)
            img = draw(ca, cb, n)
            if fit:
                ones = np.full(src.shape[:2], 255, np.uint8)
                acc = np.zeros((H, W), np.float32)
                for k in range(n):
                    M = fx.cam_matrix(ca.lerp(cb, k / max(1, n - 1)), W, H) @ B
                    acc += cv2.warpAffine(ones, M[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                mask = acc / n / 255.0
        else:
            img = draw(cam)
            if fit:
                M = fx.cam_matrix(cam, W, H) @ B
                mask = cv2.warpAffine(np.full(src.shape[:2], 255, np.uint8), M[:2], (W, H), flags=cv2.INTER_LINEAR,
                                      borderMode=cv2.BORDER_CONSTANT).astype(np.float32) / 255.0
        if fit:
            bg = self.background(src)
            m = mask[..., None]
            img = (img.astype(np.float32) * m + bg.astype(np.float32) * (1 - m)).astype(np.uint8)
        for fn, kw in post:
            img = fn(img, **kw)
        for e in self.pix:
            if not (e["s"] <= t <= e["e"]):
                continue
            pr = (t - e["s"]) / max(1e-6, e["e"] - e["s"])
            env = min(1.0, pr / 0.15, (1 - pr) / 0.25) if e["type"] == "tint" else 1.0
            if e["type"] == "tint":
                img = fx.tint(img, e["color"], e["strength"] * max(0, env))
            elif e["type"] == "bw":
                img = fx.desaturate(img, min(1.0, pr / 0.05, (1 - pr) / 0.05, 1.0))
            elif e["type"] == "glow":
                img = fx.glow(img, e["amount"])
            elif e["type"] == "chromatic":
                img = fx.rgb_split(img, e["amount"] * W * 0.004)
            elif e["type"] == "night":
                img = fx.night_grade(img, min(1.0, pr / 0.6))
            elif e["type"] == "flash":          # bright hit that decays (impact / reveal)
                img = fx.flash(img, e.get("amount", 0.9) * (1 - pr) ** 2, tuple(e.get("color", (255, 255, 255))))
            elif e["type"] == "leak":           # light leak washing over the shot (17cc 6.9 s)
                lay = fx.light_leak_layer(W, H, pr, e.get("seed", 3))
                img = fx.screen_blend(img, lay, e.get("amount", 0.8) * min(1.0, pr / 0.3, (1 - pr) / 0.3))
            elif e["type"] == "flare":
                img = fx.lens_flare(img, e.get("x", 0.5), e.get("y", 0.4), e.get("amount", 1) * min(1, pr * 4, (1 - pr) * 3))
        return img


def render(plan: dict, assembled: Path, out: Path) -> Path:
    r = Renderer(plan)
    sw, sh = plan["src"]["w"], plan["src"]["h"]
    W, H, fps = r.W, r.H, plan["fps"]
    log(f"render: {sw}x{sh} -> {W}x{H} @ {fps} ({plan['reframe']}), {len(plan['events'])} events")
    dec = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-i", str(assembled), "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "11", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            str(out)], stdin=subprocess.PIPE)
    n = sw * sh * 3
    i = 0
    total = int(round(plan["duration"] * fps))
    cv2.setNumThreads(4)
    while True:
        buf = dec.stdout.read(n)
        if len(buf) < n:
            break
        src = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3)
        enc.stdin.write(r.frame(src, i).tobytes())
        i += 1
        if i % 300 == 0:
            log(f"render: {i}/{total} frames")
    enc.stdin.close()
    enc.wait()
    dec.wait()
    if enc.returncode != 0:
        raise RuntimeError("encoder failed")
    log(f"render: done ({i} frames)")
    return out
