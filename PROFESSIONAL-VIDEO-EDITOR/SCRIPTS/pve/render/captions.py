"""ASS caption generator (rendered by libass at export).

Features: per-style animation (pop, bounce, fade, slide_up, blur_in, typewriter), active-word highlight,
emphasis words (scale + colour cycle), measured line breaking, face/HUD-aware placement inside platform safe
zones, animated number counters, hook / CTA / title cards.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

from ..util import CONFIG, FONTS, load_yaml, log

FONT_FILES = {
    "Montserrat Black": "Montserrat-Black.ttf", "Montserrat": "Montserrat-Bold.ttf", "Montserrat ExtraBold": "Montserrat-ExtraBold.ttf",
    "Anton": "Anton-Regular.ttf", "Bebas Neue": "BebasNeue-Regular.ttf", "Poppins Black": "Poppins-Black.ttf",
    "Poppins ExtraBold": "Poppins-ExtraBold.ttf", "Poppins SemiBold": "Poppins-SemiBold.ttf", "Bangers": "Bangers-Regular.ttf",
    "Creepster": "Creepster-Regular.ttf", "Permanent Marker": "PermanentMarker-Regular.ttf", "Special Elite": "SpecialElite-Regular.ttf",
    "DM Serif Display": "DMSerifDisplay-Regular.ttf", "Luckiest Guy": "LuckiestGuy-Regular.ttf",
}


def styles() -> dict:
    return load_yaml(CONFIG / "caption_styles.yaml")


@lru_cache(maxsize=64)
def _font(name: str, px: int):
    f = FONTS / FONT_FILES.get(name, "Montserrat-Bold.ttf")
    return ImageFont.truetype(str(f), px)


def text_w(text: str, font: str, px: int) -> float:
    return _font(font, max(8, px)).getlength(text)


def ass_color(hexrgb: str, alpha: float = 0.0) -> str:
    h = hexrgb.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{int(alpha * 255):02X}{b}{g}{r}".upper()


def ts(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", " ")


class ASS:
    def __init__(self, W: int, H: int):
        self.W, self.H = W, H
        self.ref = H if H >= W else H * 1.25
        self.st = styles()
        self.lines: list[str] = []
        self.used = {}

    def px(self, frac: float) -> int:
        return max(10, int(round(frac * self.ref)))

    def style_line(self, name: str) -> str:
        s = self.st[name]
        fs = self.px(s["size"])
        bold = -1 if s.get("bold") else 0
        border = 3 if s.get("box") else 1
        out_c = ass_color(s.get("box_color", s.get("outline", "000000")), 1 - s.get("box_alpha", 1)) if s.get("box") else ass_color(s.get("outline", "000000"))
        back = ass_color(s.get("shadow_color", "000000"), 1 - s.get("shadow_alpha", 0.5))
        return (f"Style: {name},{s['font']},{fs},{ass_color(s['color'])},{ass_color(s.get('highlight', s['color']))},{out_c},{back},"
                f"{bold},0,0,0,100,100,{s.get('spacing', 0)},0,{border},{self.px(s.get('outline_w', 0.004)):.0f},"
                f"{self.px(s.get('shadow', 0.0)) if s.get('shadow') else 0},5,10,10,10,1")

    def add(self, layer, s, e, style, text):
        self.used[style] = True
        self.lines.append(f"Dialogue: {layer},{ts(s)},{ts(e)},{style},,0,0,0,,{text}")

    def write(self, path: Path) -> Path:
        hdr = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {self.W}", f"PlayResY: {self.H}", "WrapStyle: 2",
               "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709", "", "[V4+ Styles]",
               "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
               "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"]
        hdr += [self.style_line(n) for n in self.used]
        hdr += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
        path.write_text("\n".join(hdr + self.lines) + "\n", encoding="utf-8")
        return path


def anim_tags(kind: str, x: int, y: int, dur_ms: int, fade_in: bool = True, fade_out: bool = True) -> str:
    fi = lambda ms: ms if fade_in else 0
    fo = lambda ms: ms if fade_out else 0
    if kind == "pop":
        return f"\\pos({x},{y})\\fscx72\\fscy72\\t(0,90,\\fscx108\\fscy108)\\t(90,170,\\fscx100\\fscy100)\\fad({fi(30)},{fo(60)})"
    if kind == "bounce":
        return (f"\\pos({x},{y})\\fscx55\\fscy55\\frz-3\\t(0,110,\\fscx118\\fscy118\\frz2)\\t(110,200,\\fscx94\\fscy94\\frz0)"
                f"\\t(200,270,\\fscx100\\fscy100)\\fad({fi(20)},{fo(70)})")
    if kind == "slide_up":
        return f"\\move({x},{y + 40},{x},{y},0,160)\\fad({fi(80)},{fo(80)})"
    if kind == "blur_in":
        return f"\\pos({x},{y})\\blur14\\fscx115\\fscy115\\t(0,240,\\blur0\\fscx100\\fscy100)\\fad({fi(60)},{fo(120)})"
    if kind == "fade":
        return f"\\pos({x},{y})\\fad({fi(120)},{fo(120)})"
    return f"\\pos({x},{y})\\fad(0,{fo(60)})"


def split_lines(words: list[str], font: str, px: int, max_w: float) -> list[list[int]]:
    """Balanced 1–2 line split measured with the real font."""
    full = " ".join(words)
    if text_w(full, font, px) <= max_w or len(words) == 1:
        return [list(range(len(words)))]
    best, bd = 1, 1e9
    for k in range(1, len(words)):
        a, b = text_w(" ".join(words[:k]), font, px), text_w(" ".join(words[k:]), font, px)
        d = max(a, b) + abs(a - b) * 0.3
        if d < bd:
            best, bd = k, d
    return [list(range(best)), list(range(best, len(words)))]


def place_y(plan_geo, chunk_mid_src: float, position: str, W: int, H: int, text_h: float) -> int:
    """Pick caption centre-y: avoid the face, stay in the 9:16 safe zone (top 10% / bottom 22% have platform UI)."""
    vertical = H > W
    top_safe, bot_safe = (0.12, 0.76) if vertical else (0.08, 0.9)
    cb = plan_geo.content_box()
    if plan_geo.mode in ("fit_blur", "fit_black") and vertical and position in ("auto", "lower") and cb[1] + cb[3] < 0.78:
        y = cb[1] + cb[3] + 0.06            # below the picture band (keeps gameplay HUD clear)
        return int(min(y, bot_safe) * H)
    y = {"lower": bot_safe - 0.02, "center": 0.5, "upper": top_safe + 0.08}.get(position, 0.68 if vertical else 0.86)
    face = plan_geo.face_canvas(chunk_mid_src)
    if face:
        fy0, fy1 = face[1], face[1] + face[3]
        th = text_h / H
        if fy0 - th < y < fy1 + th:          # caption would cover the face
            below = fy1 + th * 0.9
            above = fy0 - th * 0.9
            y = below if below <= bot_safe else (above if above >= top_safe else bot_safe)
    return int(min(max(y, top_safe), bot_safe) * H)


def build(plan: dict, geo, out: Path) -> dict:
    W, H = plan["canvas"]["w"], plan["canvas"]["h"]
    A = ASS(W, H)
    cap = plan["captions"]
    st_name = cap["style"]
    st = A.st[st_name]
    stats = {"chunks": 0, "face_overlaps_avoided": 0, "overlay_moves": 0}
    boxes = []                              # (s, e, y0, y1) of every caption chunk, so overlays never collide
    max_w = W * (0.80 if H > W else 0.70)
    if cap.get("enabled", True):
        px = A.px(st["size"])
        upper = cap.get("uppercase") or st.get("uppercase")
        emph_cols = st.get("emphasis_colors") or [st.get("highlight", "FFE600")]
        ci = 0
        for ch in cap["chunks"]:
            words = [w["w"].strip() for w in ch["words"]]
            if upper:
                words = [w.upper() for w in words]
            lines = split_lines(words, st["font"], int(px * 1.05), max_w)
            text_h = px * 1.25 * len(lines)
            mid_src = _src_time(plan, (ch["s"] + ch["e"]) / 2)
            y = place_y(geo, mid_src, cap.get("position", "auto"), W, H, text_h)
            if len(lines) == 2:
                y = int(min(y, H * 0.78 - text_h / 2))
            x = W // 2
            boxes.append((ch["s"], ch["e"], y - text_h / 2, y + text_h / 2))
            stats["chunks"] += 1
            # one Dialogue per active-word span (karaoke highlight), entry animation on the first one only
            spans = []
            ws = ch["words"]
            if st.get("active_word") and len(ws) > 1:
                for k, w in enumerate(ws):
                    s = ch["s"] if k == 0 else w["s"]
                    e = ws[k + 1]["s"] if k + 1 < len(ws) else ch["e"]
                    if e - s > 0.02:
                        spans.append((s, e, k))
            else:
                spans = [(ch["s"], ch["e"], None)]
            for si, (s, e, active) in enumerate(spans):
                parts = []
                for li, idxs in enumerate(lines):
                    seg = []
                    for k in idxs:
                        t = esc(words[k])
                        if ws[k].get("emph") and st.get("emphasis_scale", 1) > 1.001:
                            c1 = emph_cols[ci % len(emph_cols)]
                            cyc = "".join(f"\\t({j * 140},{(j + 1) * 140},\\1c{ass_color(emph_cols[(ci + j + 1) % len(emph_cols)])})"
                                          for j in range(min(4, len(emph_cols) - 1))) if len(emph_cols) > 1 else ""
                            sc = int(st["emphasis_scale"] * 100)
                            t = f"{{\\1c{ass_color(c1)}\\fscx{sc}\\fscy{sc}{cyc}}}{t}{{\\r}}"
                        elif active is not None and k == active:
                            t = f"{{\\1c{ass_color(st.get('highlight', 'FFE600'))}}}{t}{{\\r}}"
                        seg.append(t)
                    parts.append(" ".join(seg))
                body = "\\N".join(parts)
                kind = st.get("animation", "fade") if si == 0 else "static"
                last = si == len(spans) - 1
                if kind == "typewriter":
                    body = _typewriter(" ".join(words), int((e - s) * 1000))
                    tags = f"\\pos({x},{y})\\fad(0,150)"
                else:
                    # fade-in only on the first span, fade-out only on the last: no dip between karaoke spans
                    tags = anim_tags(kind, x, y, int((e - s) * 1000), fade_in=True, fade_out=last)
                A.add(1, s, e, st_name, f"{{{tags}}}{body}")
            ci += sum(1 for w in ws if w.get("emph"))
    # motion-graphics overlays (Remotion) occupy screen space too: hook/CTA must avoid them
    boxes += [(a, b, y0 * H, y1 * H) for a, b, y0, y1 in motion_bands(plan)]
    # overlays: hook / cta / title / timeskip
    for o in plan.get("overlays", []):
        s_ = A.st[o["style"]]
        txt = o["text"].upper() if s_.get("uppercase") else o["text"]
        px = A.px(s_["size"])
        lines = split_lines(txt.split(), s_["font"], px, W * 0.82)
        body = "\\N".join(" ".join(esc(txt.split()[k]) for k in idxs) for idxs in lines)
        oh = px * 1.3 * len(lines)
        y = _overlay_y(plan, o, geo, boxes, W, H, oh)
        if y != _OVERLAY_PREF.get(o["kind"], (0.5,))[0] * H:
            stats["overlay_moves"] += 1
        tags = anim_tags(s_.get("animation", "pop"), W // 2, y, int((o["e"] - o["s"]) * 1000))
        if s_.get("glow"):
            A.add(0, o["s"], o["e"], o["style"], f"{{{tags}\\bord{max(6, px // 6)}\\3c{ass_color(s_.get('glow_color', 'FFFFFF'))}\\blur{max(8, px // 5)}\\1a&HFF&}}{body}")
        A.add(2, o["s"], o["e"], o["style"], f"{{{tags}}}{body}")
    # animated counters (17cc 7.7 s): one event per 2 frames, eased count-up + pop
    for gr in plan.get("graphics", []):
        if gr["type"] != "counter":
            continue
        s_ = A.st["bold_pop"]
        fps = plan["fps"]
        n = max(6, int((gr["e"] - gr["s"]) * fps / 2))
        fb = geo.face_canvas(_src_time(plan, gr["s"]))
        x = int(W * (0.75 if not fb or fb[0] + fb[2] / 2 < 0.5 else 0.25))
        y = int(H * (0.42 if H > W else 0.4))
        col = ass_color("3CFF6E")
        for k in range(n):
            a = gr["s"] + (gr["e"] - gr["s"]) * k / n
            b = gr["s"] + (gr["e"] - gr["s"]) * (k + 1) / n
            prog = min(1.0, (k + 1) / (n * 0.7))
            val = int(round(gr["value"] * (1 - (1 - prog) ** 3)))
            tag = f"\\pos({x},{y})\\1c{col}\\fs{A.px(0.07)}" + ("\\fscx60\\fscy60\\t(0,100,\\fscx110\\fscy110)\\t(100,180,\\fscx100\\fscy100)" if k == 0 else "")
            if k == n - 1:
                tag += "\\fad(0,120)"
            A.add(3, a, b, "bold_pop", f"{{{tag}}}{val:,}{gr.get('suffix', '')}".replace(",", "."))
    A.write(out)
    log(f"captions: {stats['chunks']} chunks -> {out.name}")
    return stats


def motion_bands(plan: dict) -> list[tuple[float, float, float, float]]:
    """Approximate vertical footprint (fractions of H) of each Remotion overlay, from its template + props."""
    out = []
    for mo in plan.get("motion_overlays", []):
        p, t = mo.get("props", {}), mo.get("template", "")
        if t == "Counter":
            y = p.get("y", 0.42)
            band = (y - 0.07, y + (0.09 if p.get("label") else 0.05))
        elif t == "Callout":
            ys = (p.get("ty", 0.42), p.get("ly", 0.25))
            band = (min(ys) - 0.07, max(ys) + 0.04)
        elif t == "KineticTitle":
            y = p.get("y", 0.5)
            band = (y - 0.1, y + 0.1)
        elif t == "LowerThird":
            y = p.get("y", 0.74)
            band = (y - 0.01, y + 0.1)
        elif t == "Title3D":
            band = (0.38, 0.62)
        elif t == "TimeSkipCard":
            band = (0.0, 1.0)
        else:
            continue
        out.append((mo["s"], mo["e"], max(0.0, band[0]), min(1.0, band[1])))
    return out


_OVERLAY_PREF = {          # preferred centre-y (fraction of H) in order; first free slot wins
    "hook": (0.16, 0.24, 0.32),
    "cta": (0.60, 0.40, 0.28, 0.20, 0.50),
    "title": (0.50, 0.36, 0.28),
}


def _overlay_y(plan, o, geo, boxes, W, H, oh) -> int:
    """Centre-y for an overlay: a preferred slot if it is fully free, otherwise the lowest-cost y.
    Cost: caption collision (forbidden-ish) > eyes/mouth (face core) > picture band in fit modes >
    forehead/hair > leaving the platform safe zone > distance from the preferred slot."""
    prefs = _OVERLAY_PREF.get(o["kind"], (0.5, 0.3, 0.2))
    vertical = H > W
    if not vertical:
        prefs = (0.12,) if o["kind"] == "hook" else tuple(min(p, 0.8) for p in prefs)
    top_safe, bot_safe = (0.10, 0.78) if vertical else (0.06, 0.9)
    busy = [(y0 / H, y1 / H) for (s, e, y0, y1) in boxes if s < o["e"] and e > o["s"]]
    core, soft = [], []
    face = geo.face_canvas(_src_time(plan, (o["s"] + o["e"]) / 2))
    if face:
        fy, fh = face[1], face[3]
        core.append((fy + 0.3 * fh, fy + 0.9 * fh))     # eyes → mouth
        soft.append((fy, fy + 0.3 * fh))                 # hair / forehead
        soft.append((fy + 0.9 * fh, fy + fh))            # chin
    if getattr(geo, "mode", "") in ("fit_blur", "fit_black"):
        cb = geo.content_box()
        soft.append((cb[1], cb[1] + cb[3]))
    h = oh / H
    pad = 0.012

    def ov(y, spans, p=0.0):
        return sum(max(0.0, min(y + h / 2 + p, b) - max(y - h / 2 - p, a)) for a, b in spans) / h

    def cost(y):
        out = max(0.0, top_safe - (y - h / 2)) + max(0.0, (y + h / 2) - bot_safe)
        return (50 * ov(y, busy, pad) + 8 * ov(y, core) + 2 * ov(y, soft) + 20 * out
                + 0.6 * min(abs(y - p) for p in prefs))

    for p in prefs:                                     # an entirely free preferred slot wins outright
        if ov(p, busy, pad) == 0 and ov(p, core) == 0 and ov(p, soft) == 0 and top_safe <= p - h / 2:
            return int(p * H)
    best = min((y / 200 for y in range(10, 191)), key=cost)
    return int(best * H)


def _typewriter(text: str, dur_ms: int) -> str:
    n = max(1, len(text))
    step = min(55, max(18, int(dur_ms * 0.5 / n)))
    out = []
    for i, c in enumerate(esc(text)):
        out.append(f"{{\\alpha&HFF&\\t({i * step},{i * step + 1},\\alpha&H00&)}}{c}")
    return "".join(out)


def _src_time(plan, t):
    g = plan["segments"][0]
    for x in plan["segments"]:
        if x["out_s"] <= t:
            g = x
    return g["src_s"] + (t - g["out_s"])
