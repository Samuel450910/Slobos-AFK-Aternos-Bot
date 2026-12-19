"""Edit planner: turns analysis + profile into an explicit, reviewable edit plan.

Every decision carries a `reason` so the plan can be audited (plan.md) and edited by hand before rendering.
Variety rules: no transition repeated back-to-back, cooldowns between effects, per-minute caps.
"""
from __future__ import annotations

import random
import re
from pathlib import Path

import numpy as np

from .render.fx import TRANSITION_PURPOSE, XFADE
from .util import CONFIG, deep_merge, load_yaml, log

FLASHBACK = re.compile(r"\b(flashback|anos atrás|ano passado|lembra quando|remember when|years ago|meanwhile|enquanto isso|antigamente)\b", re.I)


# ----------------------------------------------------------------------------- profiles
def load_profile(content: str, platform: str | None) -> dict:
    p = load_yaml(CONFIG / "profiles" / "_base.yaml")
    p = deep_merge(p, load_yaml(CONFIG / "profiles" / f"{content}.yaml"))
    if platform:
        p = deep_merge(p, load_yaml(CONFIG / "profiles" / f"{platform}.yaml"))
    p["_names"] = [content, platform]
    return p


# ----------------------------------------------------------------------------- canvas / fps
STD_FPS = [23.976, 24, 25, 29.97, 30, 50, 59.94, 60]
TIERS = {"9:16": [(720, 1280), (1080, 1920), (1440, 2560), (2160, 3840)],
         "16:9": [(1280, 720), (1920, 1080), (2560, 1440), (3840, 2160)],
         "1:1": [(720, 720), (1080, 1080), (1440, 1440), (2160, 2160)],
         "4:5": [(864, 1080), (1080, 1350), (1440, 1800)]}


def snap_fps(f: float) -> float:
    return min(STD_FPS, key=lambda s: abs(s - f))


def choose_fps(src_fps: float, requested: float | None) -> float:
    s = snap_fps(src_fps)
    if requested and requested < s - 0.5:
        return snap_fps(requested)
    return s  # never raise the frame rate artificially


def choose_reframe(mode: str, src_aspect: float, canvas_aspect: float, face_ratio: float) -> str:
    if mode != "auto":
        return mode
    if abs(src_aspect - canvas_aspect) / canvas_aspect < 0.08:
        return "none"
    return "face_track" if face_ratio >= 0.45 else "fit_blur"


def content_scale(src_w, src_h, W, H, reframe) -> float:
    """How much the source pixels get enlarged on the canvas (>1 means upscale)."""
    if reframe in ("face_track", "center_crop"):
        return max(W / src_w, H / src_h)
    return min(W / src_w, H / src_h)


def choose_canvas(aspect: str, max_h: int | None, src_w: int, src_h: int, reframe: str) -> tuple[int, int, str]:
    tiers = TIERS[aspect]
    allowed = [t for t in tiers if max_h is None or t[1] <= max_h] or tiers[:1]
    best = allowed[0]
    for t in allowed:
        if content_scale(src_w, src_h, t[0], t[1], reframe) <= 1.26:
            best = t
    up = content_scale(src_w, src_h, best[0], best[1], reframe)
    note = f"{best[0]}x{best[1]} (fator de escala do conteúdo {up:.2f}{' — limitado pela resolução da fonte' if best != allowed[-1] else ''})"
    return best[0], best[1], note


# ----------------------------------------------------------------------------- keep segments
def removal_intervals(dur, audio, tr, moments, prof, talky: bool):
    pc = prof["pacing"]
    rem = []
    if pc.get("cut_silences"):
        min_sil, keep = pc["min_silence"], pc["keep_pause"]
        gaps = []
        if talky and tr.get("segments"):
            words = [w for s in tr["segments"] for w in s["words"]]
            prev_e = 0.0
            for w in words:
                gaps.append((prev_e, w["s"]))
                prev_e = w["e"]
            gaps.append((prev_e, dur))
            # require the RMS to agree a bit (avoid cutting breaths inside loud speech): accept transcript gaps directly
        else:
            gaps = list(audio.get("silences", []))
        q_ends = {round(q["e"], 2) for q in moments.get("questions", [])}
        for s, e in gaps:
            if e - s < min_sil:
                continue
            k_left = keep if s > 0.05 else 0.0
            k_right = keep if e < dur - 0.05 else 0.0
            if pc.get("dramatic_pause_keep") and any(abs(s - q) < 0.3 for q in q_ends):
                k_left = max(k_left, pc["dramatic_pause_keep"] / 2)
                k_right = max(k_right, pc["dramatic_pause_keep"] / 2)
            a, b = s + k_left, e - k_right
            if b - a > 0.08:
                rem.append((a, b, "pausa" if 0 < s and e < dur else "início/fim sem fala"))
    if pc.get("cut_fillers"):
        for f in moments.get("fillers", []):
            rem.append((f["s"] - 0.02, f["e"] + 0.02, f"muleta '{f['w']}'"))
    rem.sort()
    merged = []
    for a, b, r in rem:
        if merged and a <= merged[-1][1] + 0.05:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]), merged[-1][2])
        else:
            merged.append((a, b, r))
    return merged


def keep_segments(dur, removals, fps, min_len=0.3):
    segs, cur = [], 0.0
    for a, b, _ in removals:
        if a > cur:
            segs.append([cur, a])
        cur = max(cur, b)
    if cur < dur:
        segs.append([cur, dur])
    f = lambda x: round(x * fps) / fps
    segs = [[f(a), f(b)] for a, b in segs]
    segs = [s for s in segs if s[1] - s[0] >= min_len]
    return segs or [[0.0, f(dur)]]


# ----------------------------------------------------------------------------- main
class Timeline:
    def __init__(self, segments):
        self.s = segments

    def to_out(self, t_src):
        for g in self.s:
            if g["src_s"] - 1e-6 <= t_src <= g["src_e"] + 1e-6:
                return g["out_s"] + (t_src - g["src_s"])
        return None

    def to_src(self, t_out):
        g = self.s[0]
        for x in self.s:
            if x["out_s"] <= t_out + 1e-9:
                g = x
        return g["src_s"] + (t_out - g["out_s"])

    def nearest_join(self, t_src, tol):
        best, bd = None, tol
        for i, g in enumerate(self.s[1:], 1):
            d = abs(g["src_s"] - t_src)
            prev = self.s[i - 1]
            if prev["src_e"] - 0.05 <= t_src <= g["src_s"] + 0.05:
                d = 0
            if d <= bd:
                best, bd = i, d
        return best


def build(probe, audio, video, tr, moments, content, prof, opts) -> dict:
    rnd = random.Random(opts.get("seed", 7))
    src_fps = probe.get("fps", 30)
    fps = choose_fps(src_fps, opts.get("fps"))
    dur = probe["duration"]
    aspect = opts.get("aspect") or prof.get("canvas", {}).get("aspect") or ("9:16" if probe["orientation"] == "vertical" else "16:9")
    canvas_aspect = {"9:16": 9 / 16, "16:9": 16 / 9, "1:1": 1.0, "4:5": 0.8}[aspect]
    reframe = choose_reframe(opts.get("reframe") or prof.get("reframe", "auto"), probe["aspect"], canvas_aspect,
                             video["summary"]["face_ratio"])
    W, H, canvas_note = choose_canvas(aspect, opts.get("max_height"), probe["width"], probe["height"], reframe)
    talky = content["signals"]["speech_ratio"] > 0.35

    removals = removal_intervals(dur, audio, tr, moments, prof, talky)
    raw = keep_segments(dur, removals, fps)
    segs, out = [], 0.0
    for i, (a, b) in enumerate(raw):
        segs.append({"src_s": a, "src_e": b, "out_s": round(out, 6), "out_e": round(out + b - a, 6),
                     "join_in": {"type": "cut", "kind": "start" if i == 0 else "jump"}})
        out += b - a
    tl = Timeline(segs)
    ev, sfx, notes = [], [], []
    trc = prof["transitions"]
    used_times = []

    def free(t, gap):
        return all(abs(t - u) >= gap for u in used_times)

    # --- transitions at topic changes / scene cuts
    last_name = None
    pool_cycle = {}

    use_count = {}

    def pick(pool):
        """Least-used first (never the same twice in a row): variety without randomness-driven repetition."""
        nonlocal last_name
        opts_ = [p for p in pool if p != last_name] or list(pool)
        low = min(use_count.get(p, 0) for p in opts_)
        name = rnd.choice([p for p in opts_ if use_count.get(p, 0) == low])
        use_count[name] = use_count.get(name, 0) + 1
        last_name = name
        return name

    max_tr = max(1, int(trc["max_per_min"] * max(out, 30) / 60))
    n_tr = 0
    ov_pool = [p for p in trc.get("overlap", {}).get("pool", []) if p in XFADE]
    for kind, items in (("topic_change", moments.get("topics", [])), ("scene_cut", [{"t": c} for c in moments.get("scene_cuts", [])])):
        cfg = trc.get(kind, {})
        pool = cfg.get("pool", [])
        use_overlap = trc.get("overlap_on") == kind and ov_pool
        if not pool and not use_overlap:
            continue
        for it in items:
            if n_tr >= max_tr:
                break
            j = tl.nearest_join(it["t"], 0.8)
            if j is not None:
                t_out = segs[j]["out_s"]
            else:
                if kind == "topic_change":
                    continue  # never put a transition in the middle of a sentence
                t_out = tl.to_out(it["t"])
                if t_out is None:
                    continue
                t_out = round(t_out * fps) / fps
            if t_out < 0.8 or t_out > out - 0.8 or not free(t_out, trc.get("min_gap", 2.0)):
                continue
            why = f"{'mudança de assunto' if kind == 'topic_change' else 'corte de cena na fonte'}" + (f": “{it.get('text', '')[:40]}”" if it.get("text") else "")
            if use_overlap and j is not None:
                name = pick(ov_pool)
                d = round(trc["overlap"].get("duration", 0.5) * fps) / fps
                d = min(d, (segs[j - 1]["src_e"] - segs[j - 1]["src_s"]) * 0.45, (segs[j]["src_e"] - segs[j]["src_s"]) * 0.45)
                d = round(d * fps) / fps
                if d >= 2 / fps:
                    segs[j]["join_in"] = {"type": "xfade", "name": name, "dur": d, "reason": why}
                    used_times.append(t_out)
                    n_tr += 1
                    snd = prof["sfx"].get("overlap_transition") or prof["sfx"].get("transition")
                    if snd:
                        sfx.append({"t": t_out, "join": j, "xfade": True, "name": _rr(snd, pool_cycle, rnd), "gain_db": -3, "reason": f"xfade {name}"})
                continue
            if not pool:
                continue
            name = pick(pool)
            frames = cfg.get("frames", 8)
            ev.append({"type": "transition", "t": t_out, "join": j, "name": name, "frames": frames, "purpose": TRANSITION_PURPOSE.get(name, ""),
                       "reason": why, "seed": rnd.randint(0, 10_000)})
            if j is not None:
                segs[j]["join_in"]["kind"] = "transition"
            used_times.append(t_out)
            n_tr += 1
            cat = "glitch" if name in ("glitch", "rgb_split") else ("flash" if name.startswith("flash") else ("topic" if kind == "topic_change" and prof["sfx"].get("topic") and rnd.random() < 0.35 else "transition"))
            snd = prof["sfx"].get(cat) or prof["sfx"].get("transition")
            if snd:
                sfx.append({"t": t_out, "join": j, "name": _rr(snd, pool_cycle, rnd), "gain_db": 0, "reason": f"transição {name}"})

    # recompute out times after xfade overlaps
    out = 0.0
    for i, g in enumerate(segs):
        d = g["join_in"].get("dur", 0) if g["join_in"]["type"] == "xfade" else 0
        g["out_s"] = round(out - d, 6)
        g["out_e"] = round(g["out_s"] + g["src_e"] - g["src_s"], 6)
        out = g["out_e"]
    total = out
    tl = Timeline(segs)
    # transitions/SFX anchored to joins -> refresh times after overlaps shifted the timeline
    for item in ev + sfx:
        j = item.get("join")
        if j is not None:
            g = segs[j]
            d = g["join_in"].get("dur", 0) if g["join_in"]["type"] == "xfade" else 0
            item["t"] = round(g["out_s"] + d / 2, 6)
            if "s" in item:
                item["s"] = item["t"]
    used_times = [e["t"] for e in ev if e["type"] == "transition"]
    for g in segs:                         # an overlap occupies its whole span: start, middle, end
        if g["join_in"]["type"] == "xfade":
            d = g["join_in"]["dur"]
            used_times += [g["out_s"], g["out_s"] + d / 2, g["out_s"] + d]

    # --- jump-cut scale alternation + drift
    za = prof["zoom"]
    alt = za.get("jumpcut_alternate", [1.0, 1.0])
    k = 0
    for g in segs:
        if g["join_in"]["type"] == "cut" and g["join_in"].get("kind") == "jump":
            k += 1
        g["base_scale"] = alt[k % len(alt)]
        g["drift"] = za.get("drift", 0.0)

    # --- emphasis punches / tints
    words_src = [w for s_ in tr.get("segments", []) for w in s_["words"] if len(w["w"].strip(".,!?")) >= 4]
    punches = []
    ep = za.get("emphasis_punch", {})
    lk = prof.get("looks", {})
    tint_cfg = lk.get("emphasis_tint", {})
    tint_budget = int(tint_cfg.get("max_per_min", 0) * max(total, 60) / 60) if tint_cfg.get("enabled") else 0
    emph_sorted = sorted(moments.get("emphasis", []), key=lambda e: -e["score"])
    tint_words = {id(e) for e in emph_sorted[:tint_budget]}
    for e in moments.get("emphasis", []):
        t = tl.to_out(e["t"])
        if t is None:
            continue
        if id(e) in tint_words and free(t, 0.6):
            ev.append({"type": "tint", "s": t, "e": t + tint_cfg.get("duration", 0.3), "color": tint_cfg["color"],
                       "strength": tint_cfg["strength"], "reason": f"ênfase forte em “{e['word']}” (17cc 12.45 s)"})
            if prof["sfx"].get("tint"):
                sfx.append({"t": t, "name": _rr(prof["sfx"]["tint"], pool_cycle, rnd), "gain_db": -2, "reason": "tinta de ênfase"})
            used_times.append(t)
            continue
        if not ep.get("enabled") or not free(t, 0.5):
            continue
        lo, hi = ep["scale"]
        sc = lo + (hi - lo) * min(1.0, (e["score"] - 0.9) / 1.5)
        fin, fout = ep["frames_in"] / fps, ep["frames_out"] / fps
        s = t - fin * 0.6
        punches.append((s, s + fin + ep["hold"] + fout))
        ev.append({"type": "zoom", "s": s, "fin": fin, "hold": ep["hold"], "fout": fout, "scale": round(sc, 3),
                   "blur": ep.get("motion_blur", True), "reason": f"ênfase na palavra “{e['word']}” (score {e['score']})"})
        if prof["sfx"].get("emphasis"):
            sfx.append({"t": t, "name": _rr(prof["sfx"]["emphasis"], pool_cycle, rnd), "gain_db": -5, "reason": f"pop de ênfase “{e['word']}”"})

    # --- impacts: punch + shake
    ip = za.get("impact_punch", {})
    sh = prof.get("shake", {})
    for im in moments.get("impacts", []):
        t = tl.to_out(im["t"])
        if t is None or not free(t, 0.7) or any(a - 0.2 <= t <= b for a, b in punches):
            continue
        if ip.get("enabled"):
            fin, fout = ip["frames_in"] / fps, ip["frames_out"] / fps
            ev.append({"type": "zoom", "s": t - fin, "fin": fin, "hold": ip["hold"], "fout": fout, "scale": ip["scale"],
                       "blur": ip.get("motion_blur", True), "reason": f"impacto sonoro (força {im['strength']:.1f})"})
        if sh.get("on_impacts"):
            ev.append({"type": "shake", "s": t, "e": t + sh["duration"], "intensity": sh["intensity"], "seed": rnd.randint(0, 9999),
                       "reason": "impacto sonoro"})
        if ip.get("enabled") or sh.get("on_impacts"):
            if prof["sfx"].get("impact"):
                sfx.append({"t": t, "name": _rr(prof["sfx"]["impact"], pool_cycle, rnd), "gain_db": -1, "reason": "reforço de impacto"})
            used_times.append(t)

    # --- rhythm rule (Style Bible §6.3): never leave the picture static longer than `max_static`
    max_static = prof.get("pacing", {}).get("max_static", 0)
    if max_static and ep.get("enabled") and words_src:
        marks = sorted([0.0, total] + [e.get("t", e.get("s")) for e in ev if e["type"] in ("transition", "zoom", "tint")]
                       + [g["out_s"] for g in segs[1:]])
        lo, hi = ep["scale"]
        for a, b in zip(marks, marks[1:]):
            if b - a <= max_static:
                continue
            n_fill = int((b - a) // max_static)
            for k in range(1, n_fill + 1):
                target = a + (b - a) * k / (n_fill + 1)
                cands = [w for w in words_src if (tl.to_out(w["s"]) or -9) > a + 0.8 and (tl.to_out(w["s"]) or 1e9) < b - 0.8]
                if not cands:
                    continue
                w = min(cands, key=lambda w: abs(tl.to_out(w["s"]) - target) - 0.15 * len(w["w"]))
                t = tl.to_out(w["s"])
                fin, fout = ep["frames_in"] / fps, ep["frames_out"] / fps
                ev.append({"type": "zoom", "s": t - fin * 0.6, "fin": fin, "hold": ep["hold"] * 1.4, "fout": fout, "scale": round(lo, 3),
                           "blur": False, "reason": f"ritmo: {b - a:.1f}s sem mudança visual (regra 2–4 s) — palavra “{w['w']}”"})

    # --- irony / flashback B&W (only when the speech says so)
    if lk.get("irony_bw", {}).get("enabled"):
        for sgm in tr.get("segments", []):
            if FLASHBACK.search(sgm["text"]):
                a, b = tl.to_out(sgm["s"]), tl.to_out(sgm["e"])
                if a is not None and b is not None:
                    ev.append({"type": "bw", "s": a, "e": b, "reason": f"flashback/ironia: “{sgm['text'][:40]}”"})

    # --- global looks
    if lk.get("glow"):
        ev.append({"type": "glow", "s": 0, "e": total, "amount": lk["glow"], "reason": "look do perfil"})
    if lk.get("chromatic"):
        ev.append({"type": "chromatic", "s": 0, "e": total, "amount": lk["chromatic"], "reason": "look do perfil"})

    # --- graphics: number counters (17cc 7.7 s)
    graphics = []
    if prof.get("graphics", {}).get("number_counter"):
        last = -99
        for n in moments.get("numbers", []):
            val = re.sub(r"[^\d]", "", n["value"])
            if not val or int(val) < 10:
                continue
            t = tl.to_out(n["t"])
            if t is None or t - last < 8:
                continue
            graphics.append({"type": "counter", "s": t, "e": t + 1.8, "value": int(val), "suffix": "%" if "%" in n["value"] else "",
                             "reason": f"número falado “{n['value']}”"})
            last = t
            if prof["sfx"].get("emphasis"):
                sfx.append({"t": t, "name": "counter_tick_1", "gain_db": -6, "reason": "contador"})

    # --- captions
    words = []
    for w in (w for s in tr.get("segments", []) for w in s["words"]):
        a, b = tl.to_out(w["s"]), tl.to_out(min(w["e"], w["s"] + 1.2))
        if a is None:
            continue
        if b is None:
            b = a + max(0.12, w["e"] - w["s"])
        words.append({"w": w["w"], "s": round(a, 3), "e": round(b, 3)})
    emph_out = {round(tl.to_out(e["t"]) or -1, 3) for e in moments.get("emphasis", [])}
    for w in words:
        w["emph"] = w["s"] in emph_out
    chunks = chunk_words(words, prof["captions"])

    # --- hook & CTA overlays
    overlays = []
    lang = (tr.get("language") or "pt")[:2]
    if prof.get("hook", {}).get("enabled") and opts.get("hook"):
        overlays.append({"kind": "hook", "text": opts["hook"], "s": 0.0, "e": prof["hook"].get("duration", 2.2), "style": prof["hook"].get("style", "hook_top")})
        if prof["sfx"].get("title"):
            sfx.append({"t": 0.05, "name": "pop_2", "gain_db": -4, "reason": "entrada do gancho"})
    if prof.get("cta", {}).get("enabled") and total > 8 and not opts.get("no_cta"):
        txt = opts.get("cta") or prof["cta"].get(f"text_{'pt' if lang == 'pt' else 'en'}", "")
        if txt:
            d = prof["cta"].get("duration", 2.0)
            overlays.append({"kind": "cta", "text": txt, "s": max(0, total - d), "e": total, "style": "cta"})
            sfx.append({"t": max(0, total - d), "name": "pop_1", "gain_db": -4, "reason": "entrada do CTA"})
    for ch in opts.get("chapters", []) or []:
        t = tl.to_out(ch["t"])
        if t is not None:
            overlays.append({"kind": "title", "text": ch["title"], "s": t, "e": t + 2.2, "style": "title_card"})

    # --- music
    music = None
    mpath = opts.get("music")
    if not mpath and prof.get("music_bed"):
        cand = Path(CONFIG.parent / "MUSIC" / "beds" / f"{prof['music_bed']}.wav")
        mpath = str(cand) if cand.exists() else None
    if mpath:
        music = {"path": mpath, "offset": 0.0, "gain_db": prof["audio"]["music_gain_db"], "duck_db": prof["audio"]["music_duck_db"]}

    sfx = [s for s in sfx if 0 <= s["t"] <= total]
    sfx.sort(key=lambda s: s["t"])
    ev.sort(key=lambda e: e.get("t", e.get("s", 0)))
    # coverage stat: fraction of visual events with a sound
    vis = [e.get("t", e.get("s")) for e in ev if e["type"] in ("transition", "tint", "shake")]
    vis += [g["out_s"] + g["join_in"]["dur"] / 2 for g in segs if g["join_in"]["type"] == "xfade"]
    synced = sum(1 for v in vis if any(abs(v - s["t"]) < 0.1 for s in sfx))
    stats = {"source_duration": round(dur, 2), "output_duration": round(total, 2), "removed_s": round(dur - total, 2),
             "segments": len(segs), "transitions": sum(1 for e in ev if e["type"] == "transition") + sum(1 for g in segs if g["join_in"]["type"] == "xfade"),
             "zooms": sum(1 for e in ev if e["type"] == "zoom"), "sfx": len(sfx), "caption_chunks": len(chunks),
             "av_sync_ratio": round(synced / len(vis), 3) if vis else 1.0}
    log(f"plan: {stats}")
    return {
        "version": 1, "fps": fps, "duration": round(total, 6),
        "src": {"w": probe["width"], "h": probe["height"], "fps": src_fps, "duration": dur},
        "canvas": {"w": W, "h": H, "aspect": aspect, "note": canvas_note},
        "reframe": reframe, "profile_names": prof["_names"], "content": content,
        "segments": segs, "events": ev, "graphics": graphics, "sfx": sfx, "music": music,
        "captions": {"enabled": prof["captions"].get("enabled", True) and not opts.get("no_captions"), "style": prof["captions"]["style"],
                     "position": prof["captions"].get("position", "auto"), "uppercase": prof["captions"].get("uppercase", False), "chunks": chunks},
        "overlays": overlays, "color": prof["color"], "audio": prof["audio"], "removals": [list(r) for r in removals],
        "subject_track": video.get("subject_track", []), "language": lang, "stats": stats,
    }


def _rr(names, state, rnd):
    """Round-robin through SFX variants (no immediate repeats)."""
    key = tuple(names)
    if key not in state:
        state[key] = rnd.randint(0, len(names) - 1)
    state[key] = (state[key] + 1) % len(names)
    return names[state[key]]


def chunk_words(words, cfg):
    per, maxc = cfg.get("words_per_chunk", 3), cfg.get("max_chars", 22)
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur:
            text_len = sum(len(x["w"]) + 1 for x in cur) + len(w["w"])
            gap = w["s"] - cur[-1]["e"]
            punct = cur[-1]["w"].endswith((".", "!", "?", ",", ";", ":"))
            if len(cur) >= per or text_len > maxc or gap > 0.35 or punct:
                chunks.append(cur)
                cur = []
        cur.append(dict(w))
    if cur:
        chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        s, e = c[0]["s"], c[-1]["e"]
        nxt = chunks[i + 1][0]["s"] if i + 1 < len(chunks) else e + 0.6
        e = max(e, s + 0.28)
        if nxt - e < 0.3:
            e = nxt  # no flicker between consecutive chunks
        out.append({"s": round(s, 3), "e": round(min(e, nxt), 3), "words": c})
    return out


def plan_markdown(plan: dict, content: dict) -> str:
    L = [f"# Plano de edição — perfil {' + '.join(n.upper() for n in plan['profile_names'] if n)}", ""]
    L += [f"**Classificação:** {content['content']} ({', '.join(content['reasons'])})", ""]
    L += [f"**Canvas:** {plan['canvas']['note']} · {plan['fps']} fps · reframe `{plan['reframe']}`", ""]
    st = plan["stats"]
    L += [f"**Duração:** {st['source_duration']} s → {st['output_duration']} s (removido {st['removed_s']} s em {len(plan['removals'])} cortes)",
          f"**Eventos:** {st['transitions']} transições · {st['zooms']} zooms · {st['sfx']} SFX · {st['caption_chunks']} blocos de legenda · sincronia A/V {st['av_sync_ratio']:.0%}", ""]
    L += ["## Cortes (pausas/partes removidas)", "", "| fonte início | fonte fim | motivo |", "|---|---|---|"]
    L += [f"| {a:.2f} | {b:.2f} | {r} |" for a, b, r in plan["removals"][:80]]
    L += ["", "## Junções com transição de sobreposição", ""]
    for g in plan["segments"]:
        if g["join_in"]["type"] == "xfade":
            L.append(f"- {g['out_s']:.2f}s `{g['join_in']['name']}` {g['join_in']['dur']:.2f}s — {g['join_in'].get('reason', '')}")
    L += ["", "## Eventos visuais", "", "| tempo | tipo | detalhe | motivo |", "|---|---|---|---|"]
    for e in plan["events"]:
        t = e.get("t", e.get("s"))
        det = e.get("name") or (f"×{e['scale']}" if e["type"] == "zoom" else e.get("amount", ""))
        L.append(f"| {t:.2f} | {e['type']} | {det} {('— ' + e['purpose']) if e.get('purpose') else ''} | {e.get('reason', '')} |")
    L += ["", "## Gráficos e textos", ""]
    for g in plan["graphics"]:
        L.append(f"- {g['s']:.2f}s contador {g['value']}{g['suffix']} — {g['reason']}")
    for o in plan["overlays"]:
        L.append(f"- {o['s']:.2f}–{o['e']:.2f}s {o['kind']}: “{o['text']}”")
    L += ["", "## Sound design", "", "| tempo | som | ganho | motivo |", "|---|---|---|---|"]
    L += [f"| {s['t']:.2f} | {s['name']} | {s['gain_db']} dB | {s['reason']} |" for s in plan["sfx"]]
    if plan.get("music"):
        L += ["", f"**Música:** `{Path(plan['music']['path']).name}` offset {plan['music']['offset']:.2f}s, nível {plan['music']['gain_db']} LU em relação à voz, −{abs(plan['music']['duck_db'])} dB a mais sob a fala"]
    return "\n".join(L) + "\n"
