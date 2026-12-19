"""Frame-level visual effects (numpy/OpenCV, RGB uint8 frames).

Camera transforms are expressed as 2x3 affine matrices composed with the reframe crop, so every frame is
resampled exactly once (no quality loss from chained scaling). Motion blur is real: the frame is rendered at
several sub-frame transform states and averaged.

Cut-point transitions (TRANSITIONS) work on each side of a hard cut without needing overlapping footage,
so they never change the timeline duration. Overlap transitions (dissolve, wipes, masks) are done by
FFmpeg xfade at assembly time.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from ..util import ease


# ----------------------------------------------------------------------------- camera state
@dataclass
class Cam:
    scale: float = 1.0
    tx: float = 0.0      # pixels on canvas
    ty: float = 0.0
    rot: float = 0.0     # degrees
    cx: float = 0.5      # zoom anchor (normalized canvas)
    cy: float = 0.5
    border: int = cv2.BORDER_REFLECT_101

    def lerp(self, o: "Cam", t: float) -> "Cam":
        f = lambda a, b: a + (b - a) * t
        return Cam(f(self.scale, o.scale), f(self.tx, o.tx), f(self.ty, o.ty), f(self.rot, o.rot),
                   f(self.cx, o.cx), f(self.cy, o.cy), self.border)


def cam_matrix(cam: Cam, W: int, H: int) -> np.ndarray:
    """3x3 matrix mapping canvas coords -> transformed canvas coords."""
    ax, ay = cam.cx * W, cam.cy * H
    a = math.radians(cam.rot)
    c, s = math.cos(a) * cam.scale, math.sin(a) * cam.scale
    # translate anchor to origin, rotate+scale, translate back, then pan
    M = np.array([[c, -s, ax - c * ax + s * ay + cam.tx],
                  [s, c, ay - s * ax - c * ay + cam.ty],
                  [0, 0, 1]], dtype=np.float64)
    return M


def render_cam(src: np.ndarray, base: np.ndarray, cam: Cam, W: int, H: int) -> np.ndarray:
    """base: 3x3 matrix source->canvas (reframe). Returns canvas image."""
    M = cam_matrix(cam, W, H) @ base
    return cv2.warpAffine(src, M[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cam.border)


def blur_samples(dist: float) -> int:
    """Sub-frame samples for a displacement of `dist` px within the shutter interval."""
    return int(np.clip(dist / 2.5, 3, 24))


def render_motion_blur(src, base, cam_a: Cam, cam_b: Cam, W, H, samples: int = 6) -> np.ndarray:
    """Average sub-frame renders between two camera states (true motion blur). On very fast moves
    (whips) the samples are still several px apart -> visible copies; when the move is mostly a
    translation, a directional blur of one sample-gap length along the motion closes the gaps."""
    acc = np.zeros((H, W, 3), np.float32)
    for i in range(samples):
        acc += render_cam(src, base, cam_a.lerp(cam_b, i / max(1, samples - 1)), W, H)
    img = (acc / samples).astype(np.uint8)
    dist = cam_distance(cam_a, cam_b, W, H)
    gap = dist / max(1, samples - 1)
    if gap > 2:
        c = np.array([W / 2, H / 2, 1.0])
        d = (cam_matrix(cam_b, W, H) @ c - cam_matrix(cam_a, W, H) @ c)[:2]
        if np.hypot(*d) >= 0.6 * dist:          # translation-dominated (whip / pan)
            k = gap * 1.3 / max(1e-6, np.hypot(*d))
            img = directional_blur(img, d[0] * k, d[1] * k)
    return img


def cam_distance(a: Cam, b: Cam, W: int, H: int) -> float:
    """Approximate max pixel displacement between two camera states (decides if blur is needed)."""
    corners = np.array([[0, 0, 1], [W, 0, 1], [0, H, 1], [W, H, 1]], np.float64).T
    pa = cam_matrix(a, W, H) @ corners
    pb = cam_matrix(b, W, H) @ corners
    return float(np.max(np.hypot(*(pa[:2] - pb[:2]))))


# ----------------------------------------------------------------------------- shake
def shake_offset(t: float, seed: int, intensity: float, prog: float) -> tuple[float, float, float]:
    """Smooth pseudo-random shake (sum of sines), decaying with prog (0..1)."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * np.pi, 6)
    fr = rng.uniform(17, 29, 6)
    decay = (1 - prog) ** 1.6
    x = (math.sin(t * fr[0] + ph[0]) + 0.5 * math.sin(t * fr[1] * 1.7 + ph[1])) * intensity * decay
    y = (math.sin(t * fr[2] + ph[2]) + 0.5 * math.sin(t * fr[3] * 1.9 + ph[3])) * intensity * decay
    r = math.sin(t * fr[4] + ph[4]) * intensity * 0.06 * decay
    return x, y, r


# ----------------------------------------------------------------------------- pixel effects
def flash(img: np.ndarray, amount: float, color=(255, 255, 255)) -> np.ndarray:
    if amount <= 0:
        return img
    c = np.array(color, np.float32)
    return (img.astype(np.float32) * (1 - amount) + c * amount).astype(np.uint8)


def tint(img: np.ndarray, color, strength: float) -> np.ndarray:
    """Monochrome tint (17cc 12.45 s red emphasis)."""
    if strength <= 0:
        return img
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)[..., None] / 255.0
    col = np.array(color, np.float32)[None, None, :]
    mono = np.clip(g * col * 1.25, 0, 255)
    return (img.astype(np.float32) * (1 - strength) + mono * strength).astype(np.uint8)


def desaturate(img: np.ndarray, amount: float, contrast: float = 1.1) -> np.ndarray:
    """B&W (085f irony/flashback)."""
    if amount <= 0:
        return img
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    g = np.clip((g - 128) * contrast + 128, 0, 255)
    g3 = np.repeat(g[..., None], 3, axis=2)
    return (img.astype(np.float32) * (1 - amount) + g3 * amount).astype(np.uint8)


def night_grade(img: np.ndarray, amount: float) -> np.ndarray:
    """Day -> night (570c 22.6 s): darker, colder, more contrast."""
    if amount <= 0:
        return img
    f = img.astype(np.float32) / 255.0
    n = np.clip((f ** 1.5) * np.array([0.55, 0.65, 0.95]) * 0.85, 0, 1)
    return ((f * (1 - amount) + n * amount) * 255).astype(np.uint8)


def rgb_split(img: np.ndarray, px: float) -> np.ndarray:
    """Chromatic aberration / RGB split (horizontal channel offset)."""
    d = int(round(px))
    if d == 0:
        return img
    out = img.copy()
    out[..., 0] = np.roll(img[..., 0], d, axis=1)
    out[..., 2] = np.roll(img[..., 2], -d, axis=1)
    return out


def glitch(img: np.ndarray, amount: float, seed: int) -> np.ndarray:
    """Digital glitch: displaced horizontal slices + channel split + block noise."""
    if amount <= 0:
        return img
    rng = np.random.default_rng(seed)
    H, W = img.shape[:2]
    out = rgb_split(img, amount * W * 0.02 * rng.choice([-1, 1]))
    n = int(4 + 10 * amount)
    for _ in range(n):
        y0 = rng.integers(0, H)
        h = int(rng.integers(H // 80 + 1, H // 12 + 2))
        dx = int(rng.normal(0, W * 0.06 * amount))
        out[y0:y0 + h] = np.roll(out[y0:y0 + h], dx, axis=1)
    if amount > 0.5:
        for _ in range(int(3 * amount)):
            bx, by = rng.integers(0, W - W // 8), rng.integers(0, H - H // 20)
            out[by:by + H // 20, bx:bx + W // 8] = rng.integers(0, 255, 3)
    return out


def gaussian(img: np.ndarray, sigma: float) -> np.ndarray:
    if sigma < 0.5:
        return img
    return cv2.GaussianBlur(img, (0, 0), sigma)


def glow(img: np.ndarray, amount: float, thresh: int = 170) -> np.ndarray:
    """Bloom: blurred highlights added back (Glow 2 / c290 title glow)."""
    if amount <= 0:
        return img
    f = img.astype(np.float32)
    hi = np.clip(f - thresh, 0, 255) * (255.0 / (255 - thresh))
    s = max(img.shape[:2]) * 0.02
    b = cv2.GaussianBlur(hi, (0, 0), s)
    return np.clip(f + b * amount, 0, 255).astype(np.uint8)


def radial_blur(img: np.ndarray, amount: float, cx=0.5, cy=0.5, steps: int = 6) -> np.ndarray:
    """Zoom blur towards (cx, cy) — used by zoom-through transitions (c290 2.4 s)."""
    if amount <= 0.002:
        return img
    H, W = img.shape[:2]
    acc = np.zeros_like(img, np.float32)
    for i in range(steps):
        s = 1 + amount * i / (steps - 1)
        M = cv2.getRotationMatrix2D((cx * W, cy * H), 0, s)
        acc += cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT_101)
    return (acc / steps).astype(np.uint8)


def directional_blur(img: np.ndarray, dx: float, dy: float) -> np.ndarray:
    L = int(max(abs(dx), abs(dy)))
    if L < 2:
        return img
    k = np.zeros((L * 2 + 1, L * 2 + 1), np.float32)
    cv2.line(k, (L - int(dx / 2), L - int(dy / 2)), (L + int(dx / 2), L + int(dy / 2)), 1.0, 1)
    k /= k.sum()
    return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT_101)


# ----------------------------------------------------------------------------- procedural light (leaks, burn, flare)
def light_leak_layer(W: int, H: int, t: float, seed: int, palette=None) -> np.ndarray:
    """Soft moving colour blobs (17cc 6.9 s magenta leak). Returns float32 0..1 RGB."""
    rng = np.random.default_rng(seed)
    palette = palette or [(255, 60, 200), (140, 60, 255), (255, 140, 60), (255, 230, 120)]
    sw, sh = max(16, W // 8), max(16, H // 8)
    layer = np.zeros((sh, sw, 3), np.float32)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    for i in range(4):
        col = np.array(palette[i % len(palette)], np.float32) / 255
        px = (rng.uniform(-0.2, 1.2) + 0.35 * t * rng.choice([-1, 1])) * sw
        py = (rng.uniform(-0.1, 1.1) + 0.2 * t * rng.choice([-1, 1])) * sh
        r = rng.uniform(0.35, 0.7) * max(sw, sh)
        d = np.exp(-(((xx - px) ** 2 + (yy - py) ** 2) / (2 * r * r)))
        layer += d[..., None] * col
    layer = cv2.resize(layer, (W, H), interpolation=cv2.INTER_CUBIC)
    return np.clip(layer, 0, 1)


def screen_blend(img: np.ndarray, layer: np.ndarray, amount: float) -> np.ndarray:
    f = img.astype(np.float32) / 255
    out = 1 - (1 - f) * (1 - layer * amount)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def lens_flare(img: np.ndarray, x: float, y: float, amount: float) -> np.ndarray:
    """Point flare + horizontal anamorphic streak (c290 16.4 s)."""
    if amount <= 0:
        return img
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = (xx - x * W) / W, (yy - y * H) / W
    core = np.exp(-(dx ** 2 + dy ** 2) / 0.0008)
    halo = np.exp(-(dx ** 2 + dy ** 2) / 0.02) * 0.35
    streak = np.exp(-(dy ** 2) / 0.00004) * np.exp(-(dx ** 2) / 0.15) * 0.8
    lay = np.stack([core + halo * 0.6 + streak * 0.6, core + halo * 0.8 + streak * 0.8, core + halo + streak], -1)
    return screen_blend(img, np.clip(lay, 0, 1), amount)


# ----------------------------------------------------------------------------- transitions at a hard cut
# Each function receives side ('A' before the cut / 'B' after), p in 0..1 progress *within that side*
# (A: 0 far from cut -> 1 at cut; B: 0 at cut -> 1 end), and returns (cam_delta, post_fn, blur_hint).

@dataclass
class TStep:
    cam: Cam = field(default_factory=Cam)
    post: list = field(default_factory=list)   # list of (fn, kwargs)
    blur: bool = False


def _p(side, p):
    return ease("in", p) if side == "A" else 1 - ease("out", p)  # 0 -> 1 -> 0 around the cut


def t_zoom_in(side, p, W, H, seed):
    k = _p(side, p)
    s = 1 + (1.6 if side == "A" else 0.9) * k
    return TStep(Cam(scale=s), [(radial_blur, {"amount": 0.25 * k})], blur=True)


def t_zoom_out(side, p, W, H, seed):
    k = _p(side, p)
    s = 1 / (1 + 0.6 * k) if side == "A" else 1 + 0.5 * k
    return TStep(Cam(scale=s), [(radial_blur, {"amount": 0.15 * k})], blur=True)


def _whip(dx, dy):
    def f(side, p, W, H, seed):
        k = _p(side, p)
        sign = 1 if side == "A" else -1
        c = Cam(tx=-sign * dx * W * 0.9 * k, ty=-sign * dy * H * 0.9 * k, scale=1 + 0.08 * k)
        return TStep(c, [], blur=True)
    return f


def t_spin(side, p, W, H, seed):
    k = _p(side, p)
    rot = (120 * k) if side == "A" else (-120 * k)
    return TStep(Cam(rot=rot, scale=1 + 0.35 * k), [], blur=True)


def t_flash_white(side, p, W, H, seed):
    k = ease("in", p) if side == "A" else 1 - ease("out", p)
    k = k ** 2 if side == "A" else k
    return TStep(Cam(scale=1 + 0.05 * k), [(flash, {"amount": min(1.0, k * 1.05)})])


def t_flash_black(side, p, W, H, seed):
    k = _p(side, p)
    return TStep(Cam(), [(flash, {"amount": min(1.0, k * 1.05), "color": (0, 0, 0)})])


def t_glitch(side, p, W, H, seed):
    k = _p(side, p)
    return TStep(Cam(tx=(seed % 7 - 3) * k * 4), [(glitch, {"amount": k, "seed": seed + int(p * 97)})])


def t_rgb_split(side, p, W, H, seed):
    k = _p(side, p)
    return TStep(Cam(scale=1 + 0.06 * k), [(rgb_split, {"px": W * 0.025 * k})])


def t_blur(side, p, W, H, seed):
    k = _p(side, p)
    return TStep(Cam(scale=1 + 0.03 * k), [(gaussian, {"sigma": W * 0.025 * k})])


def t_light_leak(side, p, W, H, seed):
    k = _p(side, p)
    lay = light_leak_layer(W, H, p if side == "A" else 1 + p, seed)
    return TStep(Cam(scale=1 + 0.04 * k), [(gaussian, {"sigma": W * 0.01 * k}), (screen_blend, {"layer": lay, "amount": min(1.0, 1.5 * k)})])


def t_burn(side, p, W, H, seed):
    """Fire/burn flash with rotation (17cc 9.3 s)."""
    k = _p(side, p)
    lay = light_leak_layer(W, H, p, seed, palette=[(255, 90, 20), (255, 40, 40), (255, 200, 60), (255, 120, 0)])
    rot = 8 * k * (1 if side == "A" else -1)
    return TStep(Cam(rot=rot, scale=1 + 0.15 * k), [(screen_blend, {"layer": lay, "amount": min(1.0, 1.6 * k)})], blur=True)


def t_velocity(side, p, W, H, seed):
    k = _p(side, p)
    return TStep(Cam(scale=1 + 0.3 * k, ty=-H * 0.04 * k), [(radial_blur, {"amount": 0.12 * k})], blur=True)


TRANSITIONS = {
    "zoom_in": t_zoom_in, "zoom_out": t_zoom_out,
    "whip_left": _whip(1, 0), "whip_right": _whip(-1, 0), "whip_up": _whip(0, 1), "whip_down": _whip(0, -1),
    "spin": t_spin, "flash_white": t_flash_white, "flash_black": t_flash_black, "glitch": t_glitch,
    "rgb_split": t_rgb_split, "blur": t_blur, "light_leak": t_light_leak, "burn": t_burn, "velocity": t_velocity,
}

# Purpose of every transition — the planner uses this to choose with intent (not at random).
TRANSITION_PURPOSE = {
    "zoom_in": "avançar/entrar no assunto, energia crescente",
    "zoom_out": "recuar, revelar contexto, encerrar bloco",
    "whip_left": "passagem rápida para o próximo ponto (sequência)",
    "whip_right": "voltar / contraponto",
    "whip_up": "subir de nível, revelação",
    "whip_down": "queda, consequência",
    "spin": "virada, mudança brusca, humor",
    "flash_white": "impacto, revelação, salto de tempo curto",
    "flash_black": "pausa dramática, corte de capítulo",
    "glitch": "erro, tecnologia, tensão, terror",
    "rgb_split": "energia, música eletrônica, gameplay",
    "blur": "transição suave de pensamento/tempo",
    "light_leak": "emoção, nostalgia, mudança de tom positiva",
    "burn": "clímax, intensidade, momento 'fogo'",
    "velocity": "aceleração, montagem rápida",
}

# FFmpeg xfade names allowed as overlap transitions, grouped by purpose
# ("dissolve" is deliberately excluded: FFmpeg's dissolve is a random per-pixel dither that leaves
#  speckles on edges; a cinematic cross-dissolve is "fade")
XFADE = {"fade", "fadeblack", "fadewhite", "fadegrays", "smoothleft", "smoothright", "smoothup", "smoothdown",
         "circleopen", "circleclose", "radial", "wipeleft", "wiperight", "slideleft", "slideright", "hblur", "zoomin",
         "pixelize", "rectcrop", "circlecrop", "diagtl", "squeezeh"}
