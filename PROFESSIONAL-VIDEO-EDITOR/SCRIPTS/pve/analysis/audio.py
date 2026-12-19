"""Audio analysis: loudness, silences, energy peaks, beats, music sections, speech/music balance."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..util import ffmpeg, log

SR = 22050


def extract_wav(src: Path, dst: Path, sr: int = 48000, mono: bool = False) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    args = ["-i", str(src), "-vn", "-ar", str(sr)]
    if mono:
        args += ["-ac", "1"]
    args += ["-c:a", "pcm_s16le", str(dst)]
    ffmpeg(*args)
    return dst


def load_mono(path: Path, sr: int = SR) -> np.ndarray:
    import librosa
    y, _ = librosa.load(str(path), sr=sr, mono=True)
    return y


def loudness(y: np.ndarray, sr: int) -> dict:
    import pyloudnorm as pyln
    meter = pyln.Meter(sr)
    try:
        lufs = float(meter.integrated_loudness(y))
    except ValueError:
        lufs = float("-inf")
    peak = float(np.max(np.abs(y))) if len(y) else 0.0
    return {"lufs": lufs, "peak_dbfs": float(20 * np.log10(peak + 1e-12))}


def silences(y: np.ndarray, sr: int, thresh_db: float | None = None, min_len: float = 0.3) -> tuple[list[tuple[float, float]], float]:
    """Return (silent intervals, threshold used). Threshold adapts to the noise floor of the file."""
    import librosa
    hop = 256
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0]
    db = 20 * np.log10(rms + 1e-9)
    if thresh_db is None:
        floor = np.percentile(db, 10)
        speech = np.percentile(db, 90)
        thresh_db = float(max(floor + 0.35 * (speech - floor), floor + 6))
    quiet = db < thresh_db
    t = librosa.frames_to_time(np.arange(len(db)), sr=sr, hop_length=hop)
    out, start = [], None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = t[i]
        elif not q and start is not None:
            if t[i] - start >= min_len:
                out.append((float(start), float(t[i])))
            start = None
    if start is not None and t[-1] - start >= min_len:
        out.append((float(start), float(t[-1])))
    return out, thresh_db


def energy_curve(y: np.ndarray, sr: int, hop_s: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    import librosa
    hop = int(sr * hop_s)
    rms = librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0]
    t = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)
    return t, rms


def impact_peaks(y: np.ndarray, sr: int, max_per_min: int = 12) -> list[dict]:
    """Sudden loud transients (shouts, explosions, hits) — candidates for shake / bass hit.

    An onset only counts if its short-term level is >= +6 dB above the rolling 2 s median level, so ordinary
    speech syllables and phrase starts are not mistaken for impacts.
    """
    import librosa
    from scipy.ndimage import median_filter
    hop = 512
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    t = librosa.times_like(env, sr=sr, hop_length=hop)
    if len(env) < 10:
        return []
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=hop)[0][: len(env)]
    med = median_filter(rms, size=max(3, int(2.0 * sr / hop)), mode="nearest")
    z = (env - np.median(env)) / (np.std(env) + 1e-9)
    peaks = librosa.util.peak_pick(z.astype(np.float64), pre_max=10, post_max=10, pre_avg=40, post_avg=40, delta=2.5, wait=40)
    cand = []
    for p in peaks:
        a, b = p, min(len(rms), p + int(0.08 * sr / hop) + 1)
        ratio = float(rms[a:b].max() / (med[p] + 1e-9))
        if ratio >= 2.0 and t[p] > 0.3:
            cand.append({"t": float(t[p]), "strength": float(z[p]), "db_over": round(20 * np.log10(ratio), 1)})
    cand.sort(key=lambda d: -d["strength"])
    dur = len(y) / sr
    keep = cand[: max(1, int(max_per_min * dur / 60))]
    return sorted(keep, key=lambda d: d["t"])


def beats(y: np.ndarray, sr: int) -> dict:
    import librosa
    env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, bt = librosa.beat.beat_track(onset_envelope=env, sr=sr, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    # downbeats approximation: strongest beat phase among 4
    strengths = np.interp(bt, librosa.times_like(env, sr=sr), env) if len(bt) else np.array([])
    down = []
    if len(bt) >= 8:
        phase = int(np.argmax([strengths[i::4].mean() for i in range(4)]))
        down = bt[phase::4].tolist()
    return {"tempo": tempo, "beats": [float(b) for b in bt], "downbeats": [float(b) for b in down]}


def music_sections(y: np.ndarray, sr: int, k: int | None = None) -> list[float]:
    """Boundaries where the music/soundscape changes (novelty on chroma+mfcc)."""
    import librosa
    dur = len(y) / sr
    if dur < 8:
        return []
    hop = 2048
    mf = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=hop)
    ch = librosa.feature.chroma_stft(y=y, sr=sr, hop_length=hop)
    X = np.vstack([librosa.util.normalize(mf, axis=1), ch])
    k = k or int(np.clip(dur / 20, 2, 12))
    try:
        b = librosa.segment.agglomerative(X, k)
    except Exception:  # pragma: no cover
        return []
    return [float(x) for x in librosa.frames_to_time(b, sr=sr, hop_length=hop)[1:]]


def harmonic_ratio(y: np.ndarray) -> float:
    import librosa
    H, P = librosa.effects.hpss(y)
    return float(np.sum(H ** 2) / (np.sum(P ** 2) + 1e-9))


def analyze(wav: Path) -> dict:
    log("audio: loading")
    y = load_mono(wav)
    sr = SR
    out = {"duration": len(y) / sr}
    out.update(loudness(y, sr))
    sil, thr = silences(y, sr)
    out["silences"] = sil
    out["silence_threshold_db"] = thr
    out["impacts"] = impact_peaks(y, sr)
    out.update(beats(y, sr))
    out["sections"] = music_sections(y, sr)
    out["harmonic_ratio"] = harmonic_ratio(y[: sr * 120])
    t, rms = energy_curve(y, sr)
    out["energy"] = {"t0": 0.0, "hop": 0.05, "rms": [round(float(v), 5) for v in rms]}
    log(f"audio: {out['lufs']:.1f} LUFS, {len(sil)} silences, {len(out['impacts'])} impacts, tempo {out['tempo']:.0f}")
    return out
