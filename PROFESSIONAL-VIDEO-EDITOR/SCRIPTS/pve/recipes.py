"""Recipes (PRESETS/recipes.yaml): named effect combinations applied at a time t of the final video.

apply(plan, ["impact_moment@5.2", "irony_bw@12:3.5"]) appends ordinary plan events / SFX / motion
overlays (each with reason "receita <name>"), so the result is visible and editable in plan.json.
"""
from __future__ import annotations

import random
import re

from .util import PRESETS, load_json, load_yaml, SFX_DIR

SPEC = re.compile(r"^(?P<name>[a-z_0-9]+)@(?P<t>\d+(?:\.\d+)?)(?::(?P<dur>\d+(?:\.\d+)?))?$")


def recipes() -> dict:
    return load_yaml(PRESETS / "recipes.yaml")


def _sfx_variant(base: str, rnd: random.Random) -> str:
    lib = load_json(SFX_DIR / "library.json")
    if base in lib:
        return base
    opts = sorted(k for k in lib if re.fullmatch(rf"{re.escape(base)}_\d+", k))
    if not opts:
        raise ValueError(f"SFX '{base}' não existe em SOUND_EFFECTS/library.json")
    return rnd.choice(opts)


def parse(spec: str) -> tuple[str, float, float | None]:
    m = SPEC.match(spec.strip())
    if not m:
        raise ValueError(f"receita inválida '{spec}' (formato nome@segundos ou nome@segundos:duração)")
    return m["name"], float(m["t"]), float(m["dur"]) if m["dur"] else None


def apply(plan: dict, specs: list[str], seed: int = 7) -> list[str]:
    book = recipes()
    rnd = random.Random(seed)
    done = []
    total = plan["duration"]
    applied = set(plan.get("recipes_applied", []))
    for spec in specs:
        name, t, dur = parse(spec)
        key = f"{name}@{t:g}" + (f":{dur:g}" if dur else "")
        if key in applied:            # re-running with --from-plan does not apply it twice
            continue
        if name not in book:
            raise ValueError(f"receita '{name}' não existe (disponíveis: {', '.join(book)})")
        r = book[name]
        span = dur or (2.5 if r.get("span") else None)
        why = f"receita {name}: {r['purpose']}"
        # the recipe owns this moment: drop automatic camera/colour events that would stack on it
        lo, hi = t - 0.8, t + max(1.2, span or 0)
        plan["events"] = [e for e in plan["events"]
                          if str(e.get("reason", "")).startswith("receita") or e["type"] not in ("zoom", "shake", "tint")
                          or not (lo <= e.get("s", e.get("t", -9)) <= hi)]
        for it in r["items"]:
            s = max(0.0, t + it.get("dt", 0.0))
            if s >= total:
                continue
            ty = it["type"]
            if ty == "zoom":
                plan["events"].append({"type": "zoom", "s": s, "fin": it["fin"], "hold": it["hold"], "fout": it["fout"],
                                       "scale": it["scale"], "blur": it.get("blur", True), "reason": why})
            elif ty == "shake":
                plan["events"].append({"type": "shake", "s": s, "e": s + it["dur"], "intensity": it["intensity"],
                                       "seed": rnd.randint(0, 9999), "reason": why})
            elif ty in ("tint", "flash", "leak", "flare", "chromatic"):
                ev = {k: v for k, v in it.items() if k not in ("dt", "dur")}
                ev.update({"s": s, "e": min(total, s + it.get("dur", 0.3)), "reason": why})
                plan["events"].append(ev)
            elif ty in ("bw", "night"):
                plan["events"].append({"type": ty, "s": s, "e": min(total, s + (span or 2.0)), "reason": why})
            elif ty == "sfx":
                plan["sfx"].append({"t": s, "name": _sfx_variant(it["name"], rnd), "gain_db": it.get("gain_db", -3),
                                    "reason": why})
            elif ty == "motion":
                e_ = min(total, s + it.get("dur", 1.5))
                plan.setdefault("motion_overlays", []).append(
                    {"template": it["template"], "props": dict(it.get("props", {})), "s": s, "e": e_, "reason": why})
                if it["template"] == "TimeSkipCard":   # full-screen card: hook/CTA wait until it is gone
                    for o in plan.get("overlays", []):
                        if o["s"] < e_ and o["e"] > s and o["e"] - e_ >= 0.8:
                            o["s"] = round(e_, 3)
            else:
                raise ValueError(f"tipo de item desconhecido na receita {name}: {ty}")
        done.append(key)
    plan.setdefault("recipes_applied", []).extend(done)
    return done
