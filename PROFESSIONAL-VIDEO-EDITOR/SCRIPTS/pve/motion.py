"""Motion-graphics bridge: renders Remotion templates (TEMPLATES/remotion) to transparent ProRes 4444 clips.

plan.json -> "motion_overlays": [
  {"template": "KineticTitle", "props": {"text": "ISSO MUDOU *TUDO*"}, "s": 3.2, "e": 5.0,
   "reason": "título da seção"},                     # rendered full-canvas, composited at s..e
  {"template": "Counter", "props": {"to": 1500, "suffix": "+"}, "s": 7.7, "e": 9.9, "w": 0.6, "x": 0.5, "y": 0.2}
]
Entries without "file" are rendered here (one Remotion bundle for all of them) and get "file" filled in;
"w"/"x"/"y" (fractions of the canvas) only matter for clips smaller than the canvas.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .util import TEMPLATES, log

REMOTION = TEMPLATES / "remotion"
TEMPLATE_IDS = ("KineticTitle", "LowerThird", "Callout", "Counter", "TimeSkipCard", "Title3D")


def available() -> tuple[bool, str]:
    if not shutil.which("node"):
        return False, "Node.js não encontrado"
    if not (REMOTION / "node_modules" / "remotion").exists():
        return False, "dependências do Remotion não instaladas (cd TEMPLATES/remotion && npm ci)"
    return True, ""


def render_jobs(jobs: list[dict], timeout: int = 1800) -> list[dict]:
    """jobs: [{id, props, out, frame?}] -> results from render.mjs (one bundle for all)."""
    ok, why = available()
    if not ok:
        raise RuntimeError(f"motion graphics indisponível: {why}")
    jf = Path(jobs[0]["out"]).with_suffix(".jobs.json")
    jf.write_text(json.dumps(jobs, ensure_ascii=False))
    p = subprocess.run(["node", str(REMOTION / "render.mjs"), "--batch", str(jf)], cwd=REMOTION,
                       capture_output=True, text=True, timeout=timeout)
    jf.unlink(missing_ok=True)
    if p.returncode != 0:
        raise RuntimeError(f"Remotion falhou:\n{p.stderr[-3000:]}")
    line = [ln for ln in p.stdout.splitlines() if ln.startswith("[")][-1]
    return json.loads(line)


def render_plan_overlays(plan: dict, work: Path) -> int:
    """Render every motion overlay of the plan that has a template but no file yet."""
    todo = [(k, mo) for k, mo in enumerate(plan.get("motion_overlays", []))
            if mo.get("template") and not (mo.get("file") and Path(mo["file"]).exists())]
    if not todo:
        return 0
    cv = plan["canvas"]
    out_dir = work / "motion"
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for k, mo in todo:
        if mo["template"] not in TEMPLATE_IDS:
            raise ValueError(f"template desconhecido: {mo['template']} (disponíveis: {', '.join(TEMPLATE_IDS)})")
        props = {"width": cv["w"], "height": cv["h"], "fps": plan["fps"], "seconds": round(mo["e"] - mo["s"], 3),
                 **mo.get("props", {})}
        jobs.append({"id": mo["template"], "props": props, "out": str(out_dir / f"{k:02d}_{mo['template']}.mov")})
    log(f"motion: rendering {len(jobs)} template(s) with Remotion")
    res = render_jobs(jobs)
    for r in res:                      # a clip without alpha would black out the whole video
        pf = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt",
                             "-of", "csv=p=0", r["out"]], capture_output=True, text=True).stdout.strip()
        if not pf.startswith(("yuva", "rgba", "argb", "bgra", "gbrap")):
            raise RuntimeError(f"{r['out']} saiu sem canal alpha ({pf}) — abortado para não cobrir o vídeo")
    for (k, mo), r in zip(todo, res):
        mo["file"] = r["out"]
        mo.setdefault("w", 1.0)
        mo.setdefault("x", 0.5)
        mo.setdefault("y", 0.0)
    return len(jobs)
