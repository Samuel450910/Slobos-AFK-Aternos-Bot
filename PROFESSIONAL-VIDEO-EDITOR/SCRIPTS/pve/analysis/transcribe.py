"""Speech-to-text with word timestamps (faster-whisper), cached per file."""
from __future__ import annotations

from pathlib import Path

from ..util import CACHE, file_hash, load_json, log, save_json

DEFAULT_MODEL = "small"  # good speed/quality on CPU; use "large-v3-turbo" for best accuracy


def transcribe(audio: Path, source_for_cache: Path, model: str = DEFAULT_MODEL, language: str | None = None) -> dict:
    key = f"{file_hash(source_for_cache)}_{model}_{language or 'auto'}"
    cache = CACHE / "transcripts" / f"{key}.json"
    if cache.exists():
        log(f"transcribe: cache hit {cache.name}")
        return load_json(cache)
    from faster_whisper import WhisperModel
    import os
    log(f"transcribe: model={model} (cpu int8)")
    m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    segs, info = m.transcribe(str(audio), language=language, word_timestamps=True, vad_filter=True,
                              vad_parameters={"min_silence_duration_ms": 250}, beam_size=5,
                              condition_on_previous_text=False)
    segments = []
    for s in segs:
        words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 3)}
                 for w in (s.words or []) if w.word.strip()]
        segments.append({"s": round(s.start, 3), "e": round(s.end, 3), "text": s.text.strip(), "words": words,
                         "no_speech": round(s.no_speech_prob, 3)})
    out = {"language": info.language, "language_prob": round(info.language_probability, 3), "segments": segments,
           "model": model}
    save_json(out, cache)
    log(f"transcribe: {len(segments)} segments, language={info.language}")
    return out


def all_words(tr: dict) -> list[dict]:
    return [w for s in tr.get("segments", []) for w in s["words"]]


def refine_with_silences(tr: dict, silences: list, min_overlap: float = 0.12) -> tuple[dict, int]:
    """Whisper word timestamps drift into pauses (a word 'stretched' across a silence, a word placed
    inside the pause, the next word starting before the voice returns). Snap word edges to the measured
    RMS silences so captions, silence cuts and topic detection follow the real audio.
    Returns (transcript, n_words_fixed)."""
    if not silences:
        return tr, 0
    words = [w for seg in tr.get("segments", []) for w in seg["words"]]
    fixed = 0
    for i, w in enumerate(words):
        s, e = w["s"], w["e"]
        nxt = words[i + 1]["s"] if i + 1 < len(words) else None
        dur = e - s
        for a, b in silences:
            ov = min(e, b) - max(s, a)
            if ov < min_overlap:
                continue
            if ov >= 0.6 * dur and (nxt is None or nxt >= b - 0.05):
                # (almost) the whole word sits in the pause: it is really spoken when the voice returns
                s = b
                e = b + min(dur, 0.6) if nxt is None else min(b + min(dur, 0.6), max(nxt, b + 0.08))
            elif s < a < e and e <= b + 0.05:     # tail runs into the pause -> end where the voice stops
                e = a
            elif a <= s < b < e:                  # starts inside the pause -> start where the voice returns
                s = b
            elif s < a and b < e:                 # spans the whole pause: keep the longer side
                s, e = (s, a) if a - s >= e - b else (b, e)
        if (s, e) != (w["s"], w["e"]) and e - s >= 0.06:
            w["s"], w["e"] = round(s, 3), round(e, 3)
            fixed += 1
    for seg in tr.get("segments", []):
        if seg["words"]:
            seg["s"], seg["e"] = seg["words"][0]["s"], seg["words"][-1]["e"]
    return tr, fixed
