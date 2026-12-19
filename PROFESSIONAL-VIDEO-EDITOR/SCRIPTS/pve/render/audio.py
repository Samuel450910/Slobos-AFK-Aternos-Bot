"""Audio post: voice chain -> SFX track -> music (loudness-matched to the voice, ducked under speech)
-> loudness to target (EBU R128 measurement, explicit gain) + 4x-oversampled true-peak limiter."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

from ..util import ASSETS, SFX_DIR, ffmpeg, load_json, log, run

SR = 48000


def voice_filters(cfg: dict) -> str:
    f = ["highpass=f=75:p=2"]
    dn = cfg.get("denoise", "light")
    model = ASSETS / "models" / "rnnoise" / "sh.rnnn"
    if dn == "strong" and model.exists():
        f.append(f"arnndn=m={model}:mix=0.85")
    elif dn in ("light", "strong"):
        f.append(f"afftdn=nr={10 if dn == 'light' else 18}:nf=-42:tn=1")
    if cfg.get("voice_eq", True):
        f += ["equalizer=f=250:t=q:w=1.2:g=-2", "equalizer=f=3200:t=q:w=1.0:g=2.5", "highshelf=f=9500:g=1.5",
              "deesser=i=0.35:m=0.5:f=0.5"]
    if cfg.get("compress", True):
        f.append("acompressor=threshold=-20dB:ratio=3:attack=6:release=140:makeup=2.5:knee=4")
    return ",".join(f)


def sfx_track(plan: dict, base_gain_db: float, dst: Path) -> Path:
    n = int(round(plan["duration"] * SR)) + SR
    track = np.zeros((n, 2), np.float32)
    lib = load_json(SFX_DIR / "library.json") if (SFX_DIR / "library.json").exists() else {}
    cache = {}
    placed = 0
    for s in plan.get("sfx", []):
        meta = lib.get(s["name"])
        if not meta:
            continue
        if s["name"] not in cache:
            y, sr = sf.read(SFX_DIR / meta["file"], dtype="float32", always_2d=True)
            if y.shape[1] == 1:
                y = np.repeat(y, 2, axis=1)
            cache[s["name"]] = y
        y = cache[s["name"]]
        start = int(round((s["t"] - meta.get("peak", 0.0)) * SR))
        g = 10 ** ((base_gain_db + s.get("gain_db", 0) + meta.get("gain_db", 0)) / 20)
        a, b = max(0, start), min(n, start + len(y))
        if b > a:
            track[a:b] += y[a - start:b - start] * g
            placed += 1
    sf.write(dst, track[: n - SR], SR, subtype="FLOAT")
    log(f"audio: {placed} SFX placed")
    return dst


def music_track(plan: dict, dst: Path, voice: np.ndarray | None = None, voice_lufs: float | None = None) -> Path | None:
    m = plan.get("music")
    if not m:
        return None
    dur = plan["duration"]
    y, sr = sf.read(m["path"], dtype="float32", always_2d=True)
    if sr != SR:
        tmp = dst.with_suffix(".rs.wav")
        ffmpeg("-i", m["path"], "-ar", str(SR), "-ac", "2", str(tmp))
        y, sr = sf.read(tmp, dtype="float32", always_2d=True)
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    off = int(m.get("offset", 0) * SR)
    need = int(dur * SR)
    out = np.zeros((need, 2), np.float32)
    pos, src = 0, y[off:]
    xf = int(0.5 * SR)
    while pos < need:  # loop with crossfade if the track is shorter than the edit
        chunk = src[: need - pos]
        if pos > 0 and len(chunk) > xf:
            ramp = np.linspace(0, 1, xf)[:, None]
            out[pos - xf:pos] = out[pos - xf:pos] * (1 - ramp) + chunk[:xf] * ramp
            chunk = chunk[xf:]
        out[pos:pos + len(chunk)] = chunk
        pos += len(chunk)
        src = y
    fi, fo = int(0.4 * SR), int(min(1.5, dur / 4) * SR)
    out[:fi] *= np.linspace(0, 1, fi)[:, None]
    out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    # level: music loudness = voice loudness + gain_db (its level when nobody speaks), independent of
    # how loud the music file itself was mastered
    mus_l = _lufs(out)
    rel = m.get("gain_db", -10)
    if voice_lufs is None or voice_lufs < -45:      # (almost) no voice: the music *is* the soundtrack
        voice_lufs = -16.0
    if np.isfinite(mus_l):
        out *= 10 ** ((voice_lufs + rel - mus_l) / 20)
        log(f"audio: music {mus_l:.1f} LUFS -> {voice_lufs + rel:.1f} LUFS (voz {voice_lufs:.1f} {rel:+.0f} LU)")
    else:
        out *= 10 ** (rel / 20)
    if voice is not None and m.get("duck_db"):
        env = speech_envelope(voice, SR)[: len(out)]
        env = np.pad(env, (0, len(out) - len(env)))
        out *= (10 ** (-abs(m["duck_db"]) * env / 20))[:, None]
    sf.write(dst, out, SR, subtype="FLOAT")
    return dst


def _lufs(y: np.ndarray) -> float:
    try:
        return float(pyln.Meter(SR).integrated_loudness(y))
    except ValueError:  # shorter than one 400 ms block
        return float("-inf")


def speech_envelope(voice: np.ndarray, sr: int, lookahead: float = 0.04, attack: float = 0.06,
                    release: float = 0.45) -> np.ndarray:
    """0..1 per-sample ducking envelope: 1 while the voice is active. Gate = 10 ms RMS above
    max(-50 dBFS, voice p95 - 30 dB), 120 ms hold; smoothed with fast attack / slow release and shifted
    40 ms earlier so the music is already down when the first syllable hits."""
    mono = voice.mean(1) if voice.ndim > 1 else voice
    hop = int(0.01 * sr)
    n = len(mono) // hop
    if n == 0:
        return np.zeros(len(mono), np.float32)
    rms = np.sqrt(np.mean(mono[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    thr = max(-50.0, np.percentile(db, 95) - 30)
    act = (db > thr).astype(np.float32)
    hold = 12
    for i in np.flatnonzero(act):               # 120 ms hold bridges syllable gaps
        act[i:i + hold] = np.maximum(act[i:i + hold], 0.999)
    act = (act > 0.5).astype(np.float32)
    a_c, r_c = np.exp(-0.01 / attack), np.exp(-0.01 / release)
    env = np.zeros(n, np.float32)
    e = 0.0
    for i, x in enumerate(act):
        c = a_c if x > e else r_c
        e = c * e + (1 - c) * x
        env[i] = e
    shift = int(lookahead / 0.01)
    env = np.concatenate([env[shift:], np.repeat(env[-1:], shift)])
    return np.repeat(env, hop)


def _loudnorm_measure(inp: Path, target: float, tp: float) -> dict:
    p = run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(inp), "-af", f"loudnorm=I={target}:TP={tp}:LRA=11:print_format=json",
             "-f", "null", "-"])
    txt = p.stderr[p.stderr.rfind("{"):]
    return json.loads(txt[: txt.find("}") + 1])


def mix(plan: dict, assembled: Path, work: Path) -> Path:
    cfg = plan["audio"]
    voice = work / "voice.wav"
    ffmpeg("-i", str(assembled), "-vn", "-af", voice_filters(cfg), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(voice))
    sfx = sfx_track(plan, plan.get("sfx_gain_db", -9), work / "sfx.wav")
    v, _ = sf.read(voice, dtype="float32", always_2d=True)
    v_l = _lufs(v)
    mus = music_track(plan, work / "music.wav", v, v_l if np.isfinite(v_l) else None)
    pre = work / "premix.wav"
    ins = ["-i", str(voice), "-i", str(sfx)] + (["-i", str(mus)] if mus else [])
    k = 3 if mus else 2
    fc = "".join(f"[{i}:a]" for i in range(k)) + f"amix=inputs={k}:normalize=0:duration=first[out]"
    ffmpeg(*ins, "-filter_complex", fc, "-map", "[out]", "-c:a", "pcm_f32le", str(pre))
    target, tp = cfg.get("target_lufs", -14), cfg.get("true_peak", -1.0)
    final = work / "mix.wav"
    ceiling = 10 ** ((tp - 1.0) / 20)          # 1 dB margin: AAC encoding adds up to ~0.9 dB on transients
    m = _loudnorm_measure(pre, target, tp)
    gain = target - float(m["input_i"])
    for it in range(3):
        # explicit gain + TRUE-peak limiter (4x oversampled: catches inter-sample peaks), then verify
        ffmpeg("-i", str(pre), "-af",
               f"volume={gain:.2f}dB,aresample={SR * 4},alimiter=limit={ceiling:.4f}:attack=1:release=60:level=false,"
               f"aresample={SR}", "-c:a", "pcm_s24le", str(final))
        got = float(_loudnorm_measure(final, target, tp)["input_i"])
        if abs(got - target) <= 0.3:
            break
        gain += target - got                   # limiting ate some loudness: push the gain once more
    log(f"audio: {m['input_i']} LUFS -> {got:.1f} LUFS (alvo {target}, true-peak ≤ {tp - 1.0:.1f} dBTP, {it + 1} passe(s))")
    return final
