#!/usr/bin/env python3
"""Render a motion-graphics template on its own (transparent .mov or .png preview).

  .venv/bin/python SCRIPTS/motion.py KineticTitle '{"text":"ISSO MUDOU *TUDO*"}' EXPORTS/title.mov --canvas 1080x1920 --seconds 2
  .venv/bin/python SCRIPTS/motion.py Counter '{"to":1500,"suffix":"+"}' CACHE/counter.png --frame 40
Templates: KineticTitle, LowerThird, Callout, Counter, TimeSkipCard, Title3D (props: TEMPLATES/remotion/src/templates/*.tsx)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pve.motion import TEMPLATE_IDS, render_jobs  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("template", choices=TEMPLATE_IDS)
    ap.add_argument("props", help="JSON string or path to a .json file")
    ap.add_argument("out", type=Path, help=".mov (ProRes 4444 with alpha) or .png (still)")
    ap.add_argument("--canvas", default="1080x1920")
    ap.add_argument("--fps", type=float, default=30)
    ap.add_argument("--seconds", type=float, default=2.0)
    ap.add_argument("--frame", type=int)
    a = ap.parse_args()
    props = json.loads(Path(a.props).read_text() if Path(a.props).is_file() else a.props)
    w, h = (int(v) for v in a.canvas.lower().split("x"))
    job = {"id": a.template, "props": {"width": w, "height": h, "fps": a.fps, "seconds": a.seconds, **props},
           "out": str(a.out.resolve())}
    if a.frame is not None:
        job["frame"] = a.frame
    print(json.dumps(render_jobs([job]), ensure_ascii=False))


if __name__ == "__main__":
    main()
