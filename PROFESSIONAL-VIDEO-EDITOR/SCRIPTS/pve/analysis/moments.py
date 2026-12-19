"""Find editorially relevant moments from transcript + audio + video."""
from __future__ import annotations

import re

import numpy as np

EMPHASIS_WORDS = set("""
nunca sempre muito demais incrível absurdo insano impossível melhor pior maior menor mais rápido segredo verdade
importante cuidado atenção olha grátis primeiro único todo todos ninguém nada tudo zero milhão milhões bilhão
viral viralizar algoritmo erro errado certo funciona funcionou banido ganhar perder morreu
never always very insane crazy impossible best worst biggest secret truth important careful free first only everyone
nobody nothing everything million billion viral algorithm wrong right works banned win lose died huge massive
""".split())
DISCOURSE = re.compile(r"^(agora|então|mas|porém|primeiro|segundo|terceiro|depois|por fim|finalmente|enfim|inclusive|now|so|but|first|second|third|next|then|finally|anyway|okay|ok|alright|bom)\b", re.I)
FILLERS = {"um", "uh", "uhm", "hum", "hmm", "ah", "eh", "éé", "ééé", "ahn", "tipo", "né", "er", "erm"}
LAUGH = re.compile(r"(k{3,}|(ha){2,}|(he){2,}|haha|kkk|rsrs|lol|lmao|\[risos\]|\(risos\)|\[laughter\])", re.I)
NUMBER = re.compile(r"^[\d.,]+%?$|^\d")


def _word_energy(words, energy):
    rms = np.array(energy["rms"]) if energy else np.array([])
    hop = energy["hop"] if energy else 0.05
    out = []
    for w in words:
        if len(rms) == 0:
            out.append(0.0)
            continue
        a, b = int(w["s"] / hop), max(int(w["s"] / hop) + 1, int(w["e"] / hop))
        seg = rms[a:b]
        out.append(float(seg.mean()) if len(seg) else 0.0)
    return np.array(out)


def find(tr: dict, audio: dict, video: dict, profile: dict) -> dict:
    words = [w for s in tr.get("segments", []) for w in s["words"]]
    energy = audio.get("energy")
    en = _word_energy(words, energy)
    med = float(np.median(en)) if len(en) else 0.0
    emph = []
    for i, w in enumerate(words):
        clean = re.sub(r"[^\wÀ-ÿ%]", "", w["w"].lower())
        score = 0.0
        if clean in EMPHASIS_WORDS:
            score += 1.0
        if NUMBER.match(clean or "x"):
            score += 0.8
        if w["w"].rstrip().endswith(("!",)):
            score += 0.7
        if med > 0 and en[i] > med * 1.6:
            score += min(1.0, (en[i] / med - 1.6))
        if len(clean) >= 8:
            score += 0.2
        if clean in FILLERS:
            score = 0
        if score >= 0.9:
            emph.append({"t": w["s"], "e": w["e"], "word": w["w"], "score": round(score, 2), "idx": i})
    # thin emphasis to the profile frequency (one per `min_gap` seconds, keep best)
    gap = profile.get("moments", {}).get("emphasis_min_gap", 2.5)
    emph.sort(key=lambda d: -d["score"])
    chosen = []
    for e in emph:
        if all(abs(e["t"] - c["t"]) >= gap for c in chosen):
            chosen.append(e)
    chosen.sort(key=lambda d: d["t"])

    # topic changes, from WORD gaps (Whisper segments often swallow a pause): a long pause, or a
    # discourse marker / sentence end followed by a pause
    segs = tr.get("segments", [])
    topics = []
    for i in range(1, len(words)):
        a, b = words[i - 1], words[i]
        gap_s = b["s"] - a["e"]
        sentence_end = a["w"].strip().endswith((".", "?", "!"))
        if gap_s > 1.4 or (gap_s > 0.5 and (DISCOURSE.match(b["w"].strip()) or sentence_end)):
            text = " ".join(w["w"].strip() for w in words[i:i + 8])
            topics.append({"t": b["s"], "gap": round(gap_s, 2), "text": text[:60]})
    funny = [{"t": s["s"], "text": s["text"][:60]} for s in segs if LAUGH.search(s["text"])]
    fillers = [{"s": w["s"], "e": w["e"], "w": w["w"]} for w in words
               if re.sub(r"[^\wÀ-ÿ]", "", w["w"].lower()) in FILLERS and w["e"] - w["s"] < 0.8]
    numbers = [{"t": w["s"], "e": w["e"], "value": w["w"]} for w in words
               if re.match(r"^\d[\d.,]*%?$", w["w"].strip(".,!?"))]
    questions = [{"t": s["s"], "e": s["e"], "text": s["text"]} for s in segs if s["text"].strip().endswith("?")]

    # suspense: quiet + dark stretches (>= 2.5 s)
    sus = []
    samples = video.get("samples", [])
    rms = np.array(energy["rms"]) if energy else np.array([0.0])
    q_thr = np.percentile(rms, 30) if len(rms) else 0
    run_start = None
    for r in samples:
        i = int(r["t"] / energy["hop"]) if energy else 0
        quiet = (rms[min(i, len(rms) - 1)] <= q_thr) if len(rms) else False
        if r["lum"] < 70 and quiet:
            run_start = r["t"] if run_start is None else run_start
        else:
            if run_start is not None and r["t"] - run_start >= 2.5:
                sus.append({"s": run_start, "e": r["t"]})
            run_start = None

    hook = segs[0]["text"] if segs else ""
    return {"emphasis": chosen, "topics": topics, "funny": funny, "fillers": fillers, "numbers": numbers,
            "questions": questions, "impacts": audio.get("impacts", []), "suspense": sus,
            "music_changes": audio.get("sections", []), "scene_cuts": video.get("cuts", []), "hook_text": hook}
