"""Procedural music beds (original, CC0). Functional underscores — for premium music use licensed tracks in MUSIC/."""
from __future__ import annotations

import numpy as np
from scipy import signal

from .sfx_synth import SR, _norm, _reverb, impact

rng = np.random.default_rng(77)


def _loopfade(y, sec=1.0):
    n = int(sec * SR)
    y[:n] *= np.linspace(0, 1, n)[:, None]
    y[-n:] *= np.linspace(1, 0, n)[:, None]
    return y


def drone_dark(d=60.0):
    t = np.arange(int(d * SR)) / SR
    base = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.07 * t + k)) for k, f in enumerate((41.2, 41.7, 61.7, 82.4, 87.3)))
    nz = rng.standard_normal(len(t))
    b, a = signal.butter(2, [200, 900], btype="band", fs=SR)
    wind = signal.lfilter(b, a, nz) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t)) * 0.6
    y = base * 0.3 + wind * 0.4
    y = _reverb(y, 3.0, 0.4, 0.2)[: len(t)]
    st = np.stack([y, np.roll(y, int(0.013 * SR))], 1)
    return _loopfade(_norm(st, -6).astype(np.float32))


def pad_soft(d=64.0, bpm=70):
    t = np.arange(int(d * SR)) / SR
    chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7)]
    bar = 4 * 60 / bpm
    y = np.zeros_like(t)
    for i, ch in enumerate(chords * int(d / bar / 4 + 1)):
        s = i * bar
        if s >= d:
            break
        m = (t >= s) & (t < s + bar + 1.0)
        tt = t[m] - s
        env = np.minimum(1, tt / 1.2) * np.exp(-np.maximum(0, tt - bar) * 3)
        y[m] += sum(signal.sawtooth(2 * np.pi * f * tt) + signal.sawtooth(2 * np.pi * f * 1.004 * tt) for f in ch) * env
    b, a = signal.butter(2, 1400, fs=SR)
    y = signal.lfilter(b, a, y)
    y = _reverb(y, 2.5, 0.35, 0.4)[: len(t)]
    return _loopfade(_norm(np.stack([y, np.roll(y, 600)], 1), -8).astype(np.float32))


def beat_upbeat(d=64.0, bpm=110):
    n = int(d * SR)
    y = np.zeros(n)
    beat = 60 / bpm
    k, _ = impact(130, 45, 0.3, 0.3, 0.0, 0.05)
    sn_t = np.arange(int(0.2 * SR)) / SR
    sn = rng.standard_normal(len(sn_t)) * np.exp(-sn_t * 22)
    b, a = signal.butter(2, 1800, btype="high", fs=SR)
    sn = signal.lfilter(b, a, sn) * 0.5
    hh_t = np.arange(int(0.05 * SR)) / SR
    bh, ah = signal.butter(2, 7000, btype="high", fs=SR)
    hh = signal.lfilter(bh, ah, rng.standard_normal(len(hh_t))) * np.exp(-hh_t * 80) * 0.25
    bass_notes = [55.0, 55.0, 43.65, 49.0]
    i = 0
    while i * beat < d:
        s = int(i * beat * SR)
        if i % 2 == 0:
            y[s:s + len(k)] += k[: n - s, 0]
        else:
            y[s:s + len(sn)] += sn[: n - s]
        for h in (0, 0.5):
            hs = int((i + h) * beat * SR)
            y[hs:hs + len(hh)] += hh[: max(0, n - hs)]
        bt = np.arange(int(beat * SR * 0.9)) / SR
        f = bass_notes[(i // 4) % 4]
        bs = np.sin(2 * np.pi * f * bt) * np.exp(-bt * 3) * 0.35
        y[s:s + len(bs)] += bs[: n - s]
        i += 1
    return _loopfade(_norm(np.stack([y, y], 1), -6).astype(np.float32), 0.3)


BEDS = {
    "drone_dark": (drone_dark, "Drone escuro de tensão (HORROR)"),
    "pad_soft": (pad_soft, "Pad harmônico suave (CINEMATIC/DOCUMENTARY)"),
    "beat_upbeat": (beat_upbeat, "Batida simples 110 BPM (teste de beat-sync / ENTERTAINMENT)"),
}
