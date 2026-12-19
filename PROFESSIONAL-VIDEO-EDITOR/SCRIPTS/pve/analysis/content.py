"""Content-type classification -> edit profile scores (explainable heuristics)."""
from __future__ import annotations

import re

HUMOR = r"\b(k{3,}|(ha){2,}|(he){2,}|rs{2,}|lol|lmao|haha\w*|kkk\w*|engraçad\w*|funny|piada|meme|zuei\w*|bruh)\b"
HORROR = r"\b(medo|assustador\w*|terror|horror|fantasma\w*|monstro\w*|scary|creepy|ghost\w*|haunted|demon\w*|sombri\w*|morte|death|grit\w*|escur\w*|dark)\b"
DOC = r"\b(história|historia|history|século|century|ciência|science|pesquis\w*|research|dados|data|estudo\w*|study|década\w*|decade\w*|segundo (os|a)|according|percent|porcento|milh(ão|ões)|million|billion|bilh(ão|ões))\b"
GAME = r"\b(jog\w*|game\w*|gameplay|servidor|server|minecraft|roblox|fortnite|level|nível|boss|xp|spawn|craft\w*|player|jogador\w*|kill\w*|round|partida|rank\w*)\b"
CINE = r"\b(viagem|travel|paisagem|landscape|sunset|pôr do sol|cinematic|vlog)\b"


def _rate(pattern: str, text: str) -> float:
    n = len(re.findall(pattern, text, flags=re.I))
    words = max(1, len(text.split()))
    return min(1.0, n / words * 40)  # ~2.5% keyword density -> 1.0


def classify(probe: dict, audio: dict, video: dict, tr: dict) -> dict:
    text = " ".join(s["text"] for s in tr.get("segments", []))
    dur = max(1.0, probe.get("duration", 1))
    speech = sum(s["e"] - s["s"] for s in tr.get("segments", [])) / dur
    v = video["summary"]
    sig = {
        "speech_ratio": round(speech, 3), "face_ratio": round(v["face_ratio"], 3), "hud": round(v["hud_score"], 3),
        "flat": round(v["flat_mean"], 3), "dark": round(v["dark_ratio"], 3), "sat": round(v["sat_mean"], 1),
        "motion": round(v["motion_mean"], 2), "harmonic": round(audio.get("harmonic_ratio", 1), 2),
        "kw_humor": _rate(HUMOR, text), "kw_horror": _rate(HORROR, text), "kw_doc": _rate(DOC, text),
        "kw_game": _rate(GAME, text), "kw_cine": _rate(CINE, text),
    }
    sc = {
        "entertainment": 0.35 + 0.5 * sig["face_ratio"] * min(1, speech * 1.5) + 0.6 * sig["kw_humor"],
        "gameplay": 0.9 * sig["hud"] + 0.6 * sig["kw_game"] + (0.2 if sig["face_ratio"] < 0.3 and sig["sat"] > 70 else 0),
        "cinematic": (0.45 if speech < 0.25 else 0) + 0.25 * (sig["harmonic"] > 2.5) + 0.4 * sig["kw_cine"]
                      + (0.15 if v["sharp_mean"] > 150 and sig["sat"] < 110 else 0),
        "documentary": 0.6 * sig["kw_doc"] + (0.2 if speech > 0.6 and sig["face_ratio"] < 0.5 else 0),
        "animation": 1.4 * max(0.0, sig["flat"] - 0.18) + (0.1 if sig["face_ratio"] < 0.2 else 0),
        "horror": 0.9 * sig["kw_horror"] + 0.6 * max(0.0, sig["dark"] - 0.25),
    }
    content = max(sc, key=sc.get)
    vertical = probe.get("orientation") == "vertical"
    platform = "shorts" if (vertical or dur <= 75) else "youtube"
    reasons = []
    if content == "entertainment":
        reasons.append(f"rosto em {sig['face_ratio']:.0%} do vídeo e fala em {speech:.0%}")
    if content == "gameplay":
        why = []
        if sig["hud"] > 0.3:
            why.append(f"HUD estático nas bordas ({sig['hud']:.2f})")
        if sig["kw_game"] > 0:
            why.append(f"vocabulário de jogo ({sig['kw_game']:.2f})")
        if sig["face_ratio"] < 0.3 and sig["sat"] > 70:
            why.append("imagem saturada sem rosto")
        reasons.append(" + ".join(why) or "sinais fracos de gameplay (maior pontuação relativa)")
    if content == "horror":
        reasons.append(f"termos de terror ({sig['kw_horror']:.2f}) / cenas escuras {sig['dark']:.0%}")
    if content == "documentary":
        reasons.append(f"vocabulário informativo ({sig['kw_doc']:.2f})")
    if content == "animation":
        reasons.append(f"áreas de cor chapada ({sig['flat']:.2f})")
    if content == "cinematic":
        reasons.append("pouca fala, trilha harmônica, imagem nítida")
    reasons.append(f"{'vertical' if vertical else probe.get('orientation')} · {dur:.0f}s → {platform}")
    return {"content": content, "platform": platform, "humor": sig["kw_humor"] > 0.25, "scores": {k: round(v, 3) for k, v in sc.items()},
            "signals": sig, "reasons": reasons}
