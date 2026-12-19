"""Automatic review of an export: loudness, peaks, black/frozen frames, specs vs source, sync, contact sheet."""
from __future__ import annotations

import re
from pathlib import Path

from .probe import probe
from .util import ffmpeg, log, run


def measure_loudness(path: Path) -> dict:
    p = run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = p.stderr[p.stderr.rfind("Summary:"):]
    g = lambda pat: float(re.search(pat, tail).group(1)) if re.search(pat, tail) else None
    return {"lufs": g(r"I:\s+(-?[\d.]+) LUFS"), "lra": g(r"LRA:\s+(-?[\d.]+) LU"), "true_peak": g(r"Peak:\s+(-?[\d.]+) dBFS")}


def detect(path: Path) -> dict:
    p = run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-vf", "blackdetect=d=0.25:pix_th=0.06,freezedetect=n=0.002:d=1.5",
             "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", p.stderr)
    freezes = re.findall(r"freeze_start: ([\d.]+)", p.stderr)
    return {"black": [(float(a), float(b)) for a, b in blacks], "freeze": [float(x) for x in freezes]}


def contact_sheet(path: Path, dst: Path, dur: float, n: int = 24) -> Path:
    fps = n / max(dur, 1)
    cols = 6
    ffmpeg("-i", str(path), "-vf", f"fps={fps:.5f},scale=270:-2,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6,"
           f"tile={cols}x{-(-n // cols)}:padding=4:color=black", "-frames:v", "1", str(dst))
    return dst


def review(out: Path, plan: dict, src_info: dict, preset: dict, cap_stats: dict) -> dict:
    info = probe(out)
    loud = measure_loudness(out)
    det = detect(out)
    warn, ok = [], []
    tgt = plan["audio"].get("target_lufs", -14)
    if loud["lufs"] is not None and abs(loud["lufs"] - tgt) > 1.0:
        warn.append(f"Loudness {loud['lufs']} LUFS fora do alvo {tgt}")
    else:
        ok.append(f"Loudness {loud['lufs']} LUFS (alvo {tgt})")
    tp_max = plan["audio"].get("true_peak", -1.0)
    if loud["true_peak"] is not None and loud["true_peak"] > tp_max + 0.2:
        warn.append(f"True peak alto: {loud['true_peak']} dBTP (máx {tp_max})")
    else:
        ok.append(f"True peak {loud['true_peak']} dBTP (máx {plan['audio'].get('true_peak', -1.0)})")
    if info["fps"] > src_info["fps"] + 0.5:
        warn.append("FPS acima da fonte")
    else:
        ok.append(f"{info['fps']:.3f} fps (fonte {src_info['fps']:.3f})")
    ok.append(f"Resolução {info['width']}x{info['height']} — {plan['canvas']['note']}")
    mbps = info["bitrate"] / 1e6
    src_mbps = src_info["bitrate"] / 1e6
    ok.append(f"Bitrate {mbps:.1f} Mbps (fonte {src_mbps:.1f} Mbps)")
    if abs(info["duration"] - plan["duration"]) > 0.25:
        warn.append(f"Duração {info['duration']:.2f}s difere do plano {plan['duration']:.2f}s")
    real_black = [b for b in det["black"] if b[0] > 0.3 and b[1] < info["duration"] - 0.3]
    if real_black:
        warn.append(f"Quadros pretos: {real_black[:5]}")
    if det["freeze"]:
        warn.append(f"Possível imagem congelada em {det['freeze'][:5]}")
    sync = plan["stats"].get("av_sync_ratio", 1)
    (ok if sync >= 0.85 else warn).append(f"Sincronia SFX/visual {sync:.0%} (meta ≥ 85%, referências 86–90%)")
    sheet = contact_sheet(out, out.with_name(out.stem + "_contact.jpg"), info["duration"])
    rep = {"output": str(out), "specs": {k: info.get(k) for k in ("width", "height", "fps", "duration", "vcodec", "bitrate")},
           "loudness": loud, "detect": det, "ok": ok, "warnings": warn, "contact_sheet": str(sheet), "captions": cap_stats}
    log(f"qc: {len(ok)} ok, {len(warn)} warnings")
    return rep


def report_md(rep: dict) -> str:
    L = ["# Revisão automática (QC)", "", f"Arquivo: `{Path(rep['output']).name}`", ""]
    L += ["## ✅ Aprovado"] + [f"- {x}" for x in rep["ok"]] + [""]
    L += ["## ⚠️ Atenção"] + ([f"- {x}" for x in rep["warnings"]] or ["- nenhum"]) + [""]
    L += [f"Contact sheet: `{Path(rep['contact_sheet']).name}`"]
    return "\n".join(L) + "\n"
