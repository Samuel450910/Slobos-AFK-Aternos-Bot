#!/usr/bin/env python3
"""Beat montage: cut several clips to a music track (cuts, punches and transitions on the beat).

  .venv/bin/python SCRIPTS/beat_montage.py clip1.mp4 clip2.mp4 ... --music MUSIC/user/track.mp3 \
        --name montagem --profile gameplay --preset shorts_1080p --seconds 30

How it edits (same engine / audio / export / QC as SCRIPTS/edit.py):
  * beat grid + downbeats + energy + section changes of the music (librosa);
  * shot length follows the music energy: 4 beats in calm parts, 2 in normal, 1 in the loudest parts
    (reference c290 42.9–45.4 s: accelerated montage, cuts every 0.1–0.3 s in the peak);
  * each shot takes the most active window (motion) of a clip, never reusing footage;
  * every cut is ON a beat; punch-in on downbeats, a cut-point transition (with blur) at each music
    section change; no extra SFX — the music carries the rhythm;
  * clip audio is muted, the music is loudness-normalised (-14 LUFS, TP -1).
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pve import planner, qc  # noqa: E402
from pve.analysis import audio as a_audio  # noqa: E402
from pve.analysis import video as a_video  # noqa: E402
from pve.beatsync import beat_grid  # noqa: E402
from pve.probe import probe  # noqa: E402
from pve.render import audio, engine, export  # noqa: E402
from pve.render.export import presets  # noqa: E402
from pve.util import EXPORTS, PROJECTS, ffmpeg, log, save_json  # noqa: E402


def fit_clip(src: Path, info: dict, W: int, H: int, fps: float, out: Path) -> Path:
    """Clip -> canvas size, CFR, no audio. Mismatched aspect: blurred fill behind the fitted picture."""
    if out.exists():
        return out
    sa, ca = info["width"] / info["height"], W / H
    if abs(sa - ca) < 0.02:
        vf = f"fps={fps},scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p"
    else:
        vf = (f"fps={fps},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"gblur=sigma=40,eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p")
    ffmpeg("-i", str(src), "-an", "-filter_complex", vf, "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", str(out))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="+", type=Path)
    ap.add_argument("--music", required=True, type=Path)
    ap.add_argument("--name", default="montage")
    ap.add_argument("--profile", default="gameplay")
    ap.add_argument("--preset", default="shorts_1080p")
    ap.add_argument("--seconds", type=float, default=None, help="duração (padrão: menor entre música e material)")
    ap.add_argument("--music-start", type=float, default=None, help="início na música (padrão: começa num downbeat)")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rnd = random.Random(a.seed)

    proj = PROJECTS / a.name
    work = proj / "work"
    work.mkdir(parents=True, exist_ok=True)
    prof = planner.load_profile(a.profile, None)
    pr = presets()[a.preset]

    # --- canvas: preset aspect, never above what the best clip supports (no artificial upscale)
    infos = [probe(c.resolve()) for c in a.clips]
    best = max(infos, key=lambda i: i["width"] * i["height"])
    aspect = pr["aspect"] if pr["aspect"] != "source" else best.get("aspect", "16:9")
    W, H, note = planner.choose_canvas(aspect, pr["height"], best["width"], best["height"], "fit_blur")
    fps = planner.choose_fps(min(i["fps"] for i in infos), None)
    log(f"montage: canvas {W}x{H} @ {fps} ({note})")

    # --- music analysis
    g = beat_grid(a.music)
    if g["pulse_clarity"] < 1.45 or len(g["beats"]) < 8:
        sys.exit(f"A música não tem pulso claro (clareza {g['pulse_clarity']}) — escolha uma faixa com batida.")
    beats = np.array(g["beats"])
    downs = set(np.round(g["downbeats"], 3))
    y = a_audio.load_mono(a.music)
    et, erms = a_audio.energy_curve(y, a_audio.SR)
    sections = a_audio.music_sections(y, a_audio.SR)

    # --- footage analysis: per clip motion curve
    fitted, motion = [], []
    for k, (c, inf) in enumerate(zip(a.clips, infos)):
        f = fit_clip(c.resolve(), inf, W, H, fps, work / f"clip{k:02d}.mp4")
        fitted.append(f)
        v = a_video.analyze(f)
        motion.append((np.array([r["t"] for r in v["samples"]]), np.array([r["motion"] for r in v["samples"]])))
    footage = sum(float(i["duration"]) for i in infos)

    # --- shot slots on the beat grid
    start = a.music_start if a.music_start is not None else float(min(downs or {beats[0]}))
    b = beats[beats >= start - 1e-3]
    total = min(a.seconds or 1e9, b[-1] - b[0], footage * 0.9)
    e_ref = np.percentile(erms, [40, 85])
    slots, i = [], 0
    while i < len(b) - 1 and b[i] - b[0] < total:
        en = float(np.interp(b[i], et, erms))
        step = 4 if en < e_ref[0] else (2 if en < e_ref[1] else 1)
        j = min(len(b) - 1, i + step)
        if b[j] - b[i] < 0.3 and j + 1 < len(b):   # never shorter than ~0.3 s
            j += 1
        slots.append((float(b[i] - b[0]), float(b[j] - b[0]), float(b[i])))
        i = j
    total = slots[-1][1]

    # --- fill each slot with the most active unused window of some clip
    used = [[] for _ in fitted]
    pieces = []
    for s, e, mt in slots:
        d = e - s
        best_k, best_t, best_score = None, 0.0, -1.0
        for k, (tt, mm) in enumerate(motion):
            dur = float(infos[k]["duration"])
            for t0 in np.arange(0, max(0.0, dur - d), 0.25):
                if any(t0 < u1 and t0 + d > u0 for u0, u1 in used[k]):
                    continue
                sel = (tt >= t0) & (tt <= t0 + d)
                score = float(mm[sel].mean()) if sel.any() else 0.0
                score *= 0.85 if pieces and pieces[-1][0] == k else 1.0     # prefer alternating sources
                if score > best_score:
                    best_k, best_t, best_score = k, float(t0), score
        if best_k is None:
            total = s
            break
        used[best_k].append((best_t, best_t + d))
        pieces.append((best_k, best_t, d, s, mt))
    slots = slots[: len(pieces)]
    log(f"montage: {len(pieces)} cortes em {total:.1f}s (tempo {g['tempo']:.0f} BPM)")

    # --- build the montage source (frame-exact trims) = the "assembled" input of the engine
    fc, n = [], len(pieces)
    for q, (k, t0, d, s, mt) in enumerate(pieces):
        f0, f1 = round(t0 * fps), round(t0 * fps) + round(d * fps)
        fc.append(f"[{k}:v]trim=start_frame={f0}:end_frame={f1},setpts=PTS-STARTPTS[v{q}]")
    fc.append("".join(f"[v{q}]" for q in range(n)) + f"concat=n={n}:v=1:a=0[v]")
    script = work / "montage.filter"
    script.write_text(";\n".join(fc))
    assembled = work / "assembled.mkv"
    inputs = []
    for f in fitted:
        inputs += ["-i", str(f)]
    ffmpeg(*inputs, "-f", "lavfi", "-t", f"{total + 1:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
           "-filter_complex_script", str(script), "-map", "[v]", "-map", f"{len(fitted)}:a", "-c:v", "libx264",
           "-crf", "10", "-preset", "veryfast", "-c:a", "pcm_s16le", "-shortest", str(assembled))
    dur_out = sum(round(p[2] * fps) for p in pieces) / fps

    # --- events: punch on downbeats, transition on section changes, nothing random
    ev, cut_times = [], []
    acc = 0.0
    for k, t0, d, s, mt in pieces:
        cut_times.append((round(acc * fps) / fps, mt))
        acc += round(d * fps) / fps
    sec_marks = [x - start for x in sections if x > start]
    last_tr = -9.0
    pool = [p for p in prof["transitions"].get("scene_cut", {}).get("pool", []) or ["zoom_in", "flash_white"]]
    for q, (t_out, mt) in enumerate(cut_times[1:], start=1):
        is_down = round(mt, 3) in downs
        near_section = any(abs((mt - start) - x) < 0.25 for x in sec_marks)
        if near_section and t_out - last_tr > 2.0 and 0.6 < t_out < dur_out - 0.6:
            name = pool[(len([e for e in ev if e["type"] == "transition"])) % len(pool)]
            ev.append({"type": "transition", "t": t_out, "name": name, "frames": 6, "seed": rnd.randint(0, 9999),
                       "reason": "mudança de seção da música"})
            last_tr = t_out
        elif is_down:
            sc = float(np.clip(1.08 + 0.1 * np.interp(mt, et, erms) / (e_ref[1] + 1e-9), 1.08, 1.25))
            ev.append({"type": "zoom", "s": t_out, "fin": 2 / fps, "hold": 0.12, "fout": 6 / fps, "scale": round(sc, 3),
                       "blur": True, "reason": "downbeat"})
    on_beat = sum(1 for t_out, mt in cut_times if any(abs(mt - x) < 0.02 for x in beats))

    plan = {
        "src": {"w": W, "h": H}, "fps": fps, "duration": dur_out,
        "canvas": {"w": W, "h": H, "aspect": aspect, "note": note}, "reframe": "none",
        "profile_names": prof["_names"], "content": a.profile,
        "segments": [{"src_s": 0.0, "src_e": dur_out, "out_s": 0.0, "out_e": dur_out, "join_in": {"type": "cut", "kind": "start"}}],
        "events": ev, "graphics": [], "sfx": [], "overlays": [],
        "music": {"path": str(a.music.resolve()), "offset": round(start, 3), "gain_db": 0, "duck_db": 0},
        "captions": {"enabled": False, "style": prof["captions"]["style"], "position": "auto", "uppercase": False, "chunks": []},
        "color": prof["color"], "audio": {**prof["audio"], "denoise": "none", "voice_eq": False, "compress": False},
        "removals": [], "subject_track": [], "language": "pt",
        "stats": {"cuts": len(pieces), "cuts_on_beat": on_beat, "tempo": round(g["tempo"], 1), "av_sync_ratio": on_beat / max(1, len(pieces))},
        "sfx_gain_db": -120,
    }
    save_json(plan, proj / "plan.json")
    fxv = engine.render(plan, assembled, work / "fx.mkv")
    mix = audio.mix(plan, assembled, work)
    EXPORTS.mkdir(exist_ok=True)
    out = EXPORTS / f"{a.name}_montage_{H}p.mp4"
    export.export(plan, fxv, mix, None, out, a.preset)
    rep = qc.review(out, plan, best, pr, {"chunks": 0})
    save_json(rep, proj / "qc.json")
    (proj / "qc.md").write_text(qc.report_md(rep), encoding="utf-8")
    log(f"montage: {on_beat}/{len(pieces)} cortes na batida; {sum(1 for e in ev if e['type'] == 'zoom')} punches; "
        f"{sum(1 for e in ev if e['type'] == 'transition')} transições")
    print(f"EXPORT: {out}")


if __name__ == "__main__":
    main()
