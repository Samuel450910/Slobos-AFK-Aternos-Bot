#!/usr/bin/env python3
"""PVE — edit a video end-to-end.

  python SCRIPTS/edit.py INPUT.mp4                       # auto: detect content, choose profile, edit, export, QC
  python SCRIPTS/edit.py INPUT.mp4 --profile horror --platform shorts
  python SCRIPTS/edit.py INPUT.mp4 --plan-only           # analyze + plan, then review PROJECTS/<name>/plan.md
  python SCRIPTS/edit.py INPUT.mp4 --from-plan           # render using the (possibly hand-edited) plan.json
  python SCRIPTS/edit.py INPUT.mp4 --music MUSIC/track.mp3 --preset shorts_1080p --hook "USANDO XRAY ATÉ SER BANIDO"

Stages: probe -> analyze (audio, speech, video, content, moments) -> plan -> conform -> assemble -> render FX ->
captions -> audio mix -> export -> QC. Every stage writes into PROJECTS/<name>/ so it can be inspected.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pve import planner, qc  # noqa: E402
from pve.analysis import audio as a_audio  # noqa: E402
from pve.analysis import content as a_content  # noqa: E402
from pve.analysis import moments as a_moments  # noqa: E402
from pve.analysis import transcribe as a_tr  # noqa: E402
from pve.analysis import video as a_video  # noqa: E402
from pve.beatsync import align_music  # noqa: E402
from pve.probe import probe  # noqa: E402
from pve.render import assemble, audio, captions, engine, export  # noqa: E402
from pve.util import EXPORTS, PROJECTS, load_json, log, save_json  # noqa: E402

PLATFORMS = ["shorts", "youtube"]
# every CONFIG/profiles/*.yaml is a content profile (copy one to create your own preset)
PROFILES = sorted(p.stem for p in (Path(__file__).resolve().parents[1] / "CONFIG" / "profiles").glob("*.yaml")
                  if not p.stem.startswith("_") and p.stem not in PLATFORMS)


def analyze(src: Path, proj: Path, args) -> dict:
    info = probe(src)
    if not info.get("has_video"):
        raise SystemExit("Arquivo sem vídeo.")
    save_json(info, proj / "analysis" / "probe.json")
    wav = a_audio.extract_wav(src, proj / "work" / "source_16k.wav", sr=16000, mono=True) if info.get("has_audio") else None
    au = a_audio.analyze(wav) if wav else {"silences": [], "impacts": [], "sections": [], "energy": None, "tempo": 0, "beats": []}
    tr = a_tr.transcribe(wav, src, model=args.whisper, language=args.lang) if wav else {"segments": [], "language": args.lang or "pt"}
    if tr.get("segments"):
        tr, n_fix = a_tr.refine_with_silences(tr, au.get("silences", []))
        if n_fix:
            log(f"transcript: {n_fix} word timestamps snapped to measured silences")
    vi = a_video.analyze(src)
    ct = a_content.classify(info, au, vi, tr)
    for name, obj in (("audio", au), ("transcript", tr), ("video", vi), ("content", ct)):
        save_json(obj, proj / "analysis" / f"{name}.json")
    return {"probe": info, "audio": au, "transcript": tr, "video": vi, "content": ct}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path)
    ap.add_argument("--name", help="project name (default: input file stem)")
    ap.add_argument("--profile", choices=["auto"] + PROFILES, default="auto")
    ap.add_argument("--platform", choices=["auto"] + PLATFORMS, default="auto")
    ap.add_argument("--preset", help="export preset from CONFIG/export_presets.yaml (default: per platform)")
    ap.add_argument("--fps", type=float, help="output fps (only lower than the source is honoured)")
    ap.add_argument("--reframe", choices=["auto", "face_track", "fit_blur", "fit_black", "center_crop", "none"])
    ap.add_argument("--music", help="licensed music file to use as bed")
    ap.add_argument("--hook", help="hook title shown in the first seconds")
    ap.add_argument("--cta", help="call-to-action text at the end")
    ap.add_argument("--no-cta", action="store_true")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--lang", help="speech language (pt, en, ...) — auto if omitted")
    ap.add_argument("--whisper", default="small", help="faster-whisper model: tiny/base/small/medium/large-v3-turbo")
    ap.add_argument("--plan-only", action="store_true")
    ap.add_argument("--from-plan", action="store_true", help="reuse PROJECTS/<name>/plan.json")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--recipe", action="append", default=[], metavar="NOME@SEG[:DUR]",
                    help="aplica uma receita de PRESETS/recipes.yaml no instante dado do vídeo final (repetível)")
    args = ap.parse_args()

    src = args.input.resolve()
    name = args.name or src.stem
    proj = PROJECTS / name
    work = proj / "work"
    work.mkdir(parents=True, exist_ok=True)
    log(f"project {proj}")

    A = analyze(src, proj, args)
    ct = A["content"]
    content = ct["content"] if args.profile == "auto" else args.profile
    platform = ct["platform"] if args.platform == "auto" else args.platform
    prof = planner.load_profile(content, platform)
    auto = f"{ct['content']} + {ct['platform']}"
    if (content, platform) == (ct["content"], ct["platform"]):
        log(f"profile: {auto}  ({'; '.join(ct['reasons'])})")
    else:
        log(f"profile: {content} + {platform}  (escolhido manualmente; a análise sugeria {auto}: {'; '.join(ct['reasons'])})")
    mom = a_moments.find(A["transcript"], A["audio"], A["video"], prof)
    save_json(mom, proj / "analysis" / "moments.json")

    plan_path = proj / "plan.json"
    if args.from_plan and plan_path.exists():
        plan = load_json(plan_path)
        log("plan: loaded from plan.json")
    else:
        opts = {"fps": args.fps, "reframe": args.reframe, "music": args.music, "hook": args.hook, "cta": args.cta,
                "no_cta": args.no_cta, "no_captions": args.no_captions, "seed": args.seed}
        if args.preset:
            from pve.render.export import presets
            p = presets()[args.preset]
            if p["aspect"] != "source":
                opts["aspect"] = p["aspect"]
            opts["max_height"] = p["height"]
        plan = planner.build(A["probe"], A["audio"], A["video"], A["transcript"], mom, ct | {"content": content}, prof, opts)
        plan["sfx_gain_db"] = prof["sfx"].get("gain_db", -9) if prof["sfx"].get("enabled", True) else -120
        if plan.get("music"):
            plan["music"]["offset"] = align_music(plan)
        save_json(plan, plan_path)
        (proj / "plan.md").write_text(planner.plan_markdown(plan, ct | {"content": content}), encoding="utf-8")
    done = []
    if args.recipe:
        from pve import recipes
        done = recipes.apply(plan, args.recipe, seed=args.seed)
    if done:
        log(f"recipes: {', '.join(done)}")
        save_json(plan, plan_path)
        (proj / "plan.md").write_text(planner.plan_markdown(plan, ct | {"content": content}), encoding="utf-8")
    log(f"plan -> {proj / 'plan.md'}")
    if args.plan_only:
        return

    preset = args.preset or prof.get("export_default", "shorts_1080p")
    conformed = assemble.conform(src, A["probe"], plan["fps"], work / f"conform_{plan['fps']}.mkv")
    assembled = assemble.assemble(conformed, plan, work)
    fxv = engine.render(plan, assembled, work / "fx.mkv")
    geo = engine.Geometry(plan)
    ass = work / "captions.ass"
    cap_stats = captions.build(plan, geo, ass)
    mix = audio.mix(plan, assembled, work)
    EXPORTS.mkdir(exist_ok=True)
    out = EXPORTS / f"{name}_{content}_{platform}_{plan['canvas']['h']}p.mp4"
    if plan.get("motion_overlays"):
        from pve import motion
        if motion.render_plan_overlays(plan, work):
            save_json(plan, plan_path)
    export.export(plan, fxv, mix, ass, out, preset)
    rep = qc.review(out, plan, A["probe"], export.presets()[preset], cap_stats)
    save_json(rep, proj / "qc.json")
    (proj / "qc.md").write_text(qc.report_md(rep), encoding="utf-8")
    print(qc.report_md(rep))
    print(f"\nEXPORT: {out}")


if __name__ == "__main__":
    main()
