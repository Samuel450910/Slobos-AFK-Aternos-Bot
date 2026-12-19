"""Beat analysis + synchronisation.

align_music(plan): choose the music start offset that puts the most visual events (transitions, impacts,
tints) on beats — speech cuts stay where the words are; the music is slid underneath them instead.
beat_grid(path): beats/downbeats of a music file, used by SCRIPTS/beat_montage.py to cut clips on the beat.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .util import log


MIN_CLARITY = 1.45


def beat_grid(path: str | Path, sr: int = 22050) -> dict:
    import librosa
    y, _ = librosa.load(str(path), sr=sr, mono=True)
    env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, bt = librosa.beat.beat_track(onset_envelope=env, sr=sr, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    times = librosa.times_like(env, sr=sr)
    st = np.interp(bt, times, env) if len(bt) else np.array([])
    down = []
    if len(bt) >= 8:
        ph = int(np.argmax([st[i::4].mean() for i in range(4)]))
        down = bt[ph::4]
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, units="time")
    # pulse clarity: onset strength on the beats vs the typical level. Drums/percussive beds >~1.5,
    # pads/drones ~1 (a "tempo" is still reported for them, but there is no beat to sync to)
    clarity = float(np.mean(st) / (np.median(env) + 1e-9)) if len(st) else 0.0
    return {"tempo": tempo, "pulse_clarity": round(clarity, 2), "beats": [float(b) for b in bt], "downbeats": [float(b) for b in down],
            "onsets": [float(o) for o in on], "duration": len(y) / sr}


def align_music(plan: dict, tol: float = 0.06) -> float:
    m = plan.get("music")
    if not m:
        return 0.0
    g = beat_grid(m["path"])
    beats = np.array(g["beats"])
    if len(beats) < 4 or g["pulse_clarity"] < MIN_CLARITY:
        log(f"beatsync: sem pulso claro na música (clareza {g['pulse_clarity']:.2f} < {MIN_CLARITY}) — sem alinhamento")
        return 0.0
    ev = [e.get("t", e.get("s")) for e in plan["events"] if e["type"] in ("transition", "tint", "shake")]
    ev += [s["t"] for s in plan["sfx"]]
    ev = np.array(sorted(set(round(x, 3) for x in ev)))
    if not len(ev):
        return 0.0
    period = 60.0 / max(g["tempo"], 1)
    max_off = max(0.0, g["duration"] - plan["duration"])
    best, best_score = 0.0, -1
    for off in np.arange(0, min(max_off, 32 * period) + 1e-9, 0.01):
        b = beats - off
        b = b[(b >= -0.1) & (b <= plan["duration"] + 0.1)]
        if not len(b):
            continue
        d = np.min(np.abs(ev[:, None] - b[None, :]), axis=1)
        score = int(np.sum(d < tol))
        if score > best_score:
            best, best_score = float(off), score
    log(f"beatsync: tempo {g['tempo']:.1f} BPM, offset {best:.2f}s puts {best_score}/{len(ev)} events on beats")
    return round(best, 3)
