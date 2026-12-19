"""ffprobe wrapper returning a normalized media description."""
from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

from .util import run


def probe(path: Path) -> dict:
    p = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    d = json.loads(p.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    info = {"path": str(path), "duration": float(d["format"].get("duration", 0)),
            "bitrate": int(d["format"].get("bit_rate", 0) or 0), "has_video": v is not None, "has_audio": a is not None}
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(sd["rotation"])
        if abs(rot) in (90, 270):
            w, h = h, w
        fr = Fraction(v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1")
        if fr == 0:
            fr = Fraction(v.get("r_frame_rate", "30/1"))
        info.update(width=w, height=h, fps=float(fr), fps_frac=str(fr), vcodec=v.get("codec_name"),
                    pix_fmt=v.get("pix_fmt"), vbitrate=int(v.get("bit_rate", 0) or 0),
                    color_transfer=v.get("color_transfer"), color_primaries=v.get("color_primaries"),
                    hdr=v.get("color_transfer") in ("smpte2084", "arib-std-b67"),
                    nb_frames=int(v.get("nb_frames", 0) or 0), rotation=rot)
        info["aspect"] = w / h
        info["orientation"] = "vertical" if h > w * 1.1 else ("horizontal" if w > h * 1.1 else "square")
    if a:
        info.update(acodec=a.get("codec_name"), sample_rate=int(a.get("sample_rate", 48000)),
                    channels=int(a.get("channels", 2)), abitrate=int(a.get("bit_rate", 0) or 0))
    return info
