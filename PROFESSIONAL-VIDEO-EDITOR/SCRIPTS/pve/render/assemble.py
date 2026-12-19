"""Conform source to CFR + assemble kept segments (frame-exact) with optional xfade overlaps."""
from __future__ import annotations

from pathlib import Path

from ..util import ffmpeg, log

INTER = ["-c:v", "libx264", "-crf", "10", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-x264-params", "keyint=30:min-keyint=1"]


def conform(src: Path, info: dict, fps: float, out: Path) -> Path:
    """Constant frame rate, upright, SDR BT.709, PCM 48 kHz stereo. Resolution untouched."""
    if out.exists():
        return out
    log(f"conform: {fps} fps CFR")
    vf = [f"fps={fps}"]
    if info.get("hdr"):
        vf = ["zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv"] + vf
    vf.append("format=yuv420p")
    args = ["-i", str(src)]
    if not info.get("has_audio"):
        args += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    args += ["-map", "0:v:0", "-map", "0:a:0" if info.get("has_audio") else "1:a:0", "-vf", ",".join(vf), *INTER,
             "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", "-shortest", str(out)]
    ffmpeg(*args)
    return out


def _block_filter(segs: list[dict], fps: float) -> str:
    sel = "+".join(f"between(n,{round(g['src_s'] * fps)},{round(g['src_e'] * fps) - 1})" for g in segs)
    parts = [f"[0:v]select='{sel}',setpts=N/FRAME_RATE/TB[v]"]
    n = len(segs)
    parts.append(f"[0:a]asplit={n}" + "".join(f"[s{i}]" for i in range(n)) if n > 1 else "[0:a]anull[s0]")
    for i, g in enumerate(segs):
        a, b = round(g["src_s"] * fps) / fps, round(g["src_e"] * fps) / fps
        fd = min(0.006, (b - a) / 4)
        parts.append(f"[s{i}]atrim={a:.6f}:{b:.6f},asetpts=PTS-STARTPTS,afade=t=in:d={fd:.4f},afade=t=out:st={b - a - fd:.6f}:d={fd:.4f}[c{i}]")
    parts.append("".join(f"[c{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]")
    return ";\n".join(parts)


def assemble(conformed: Path, plan: dict, work: Path) -> Path:
    out = work / "assembled.mkv"
    fps = plan["fps"]
    segs = plan["segments"]
    blocks, cur = [], []
    for g in segs:
        if g["join_in"]["type"] == "xfade" and cur:
            blocks.append(cur)
            cur = []
        cur.append(g)
    blocks.append(cur)
    files = []
    for bi, b in enumerate(blocks):
        f = work / f"block_{bi:03d}.mkv"
        script = work / f"block_{bi:03d}.filter"
        script.write_text(_block_filter(b, fps))
        ffmpeg("-i", str(conformed), "-filter_complex_script", str(script), "-map", "[v]", "-map", "[a]", "-r", str(fps),
               *INTER, "-c:a", "pcm_s16le", "-ar", "48000", str(f))
        files.append((f, sum(round(g["src_e"] * fps) - round(g["src_s"] * fps) for g in b) / fps))
    log(f"assemble: {len(segs)} segments in {len(blocks)} block(s)")
    if len(files) == 1:
        files[0][0].replace(out)
        return out
    args, fc = [], []
    for f, _ in files:
        args += ["-i", str(f)]
    vlab, alab, length = "0:v", "0:a", files[0][1]
    xjoins = [g for g in segs if g["join_in"]["type"] == "xfade"]
    for i in range(1, len(files)):
        j = xjoins[i - 1]["join_in"]
        d = j["dur"]
        off = length - d
        fc.append(f"[{vlab}][{i}:v]xfade=transition={j['name']}:duration={d:.6f}:offset={off:.6f}[v{i}]")
        fc.append(f"[{alab}][{i}:a]acrossfade=d={d:.6f}:c1=tri:c2=tri[a{i}]")
        vlab, alab = f"v{i}", f"a{i}"
        length = off + files[i][1]
    script = work / "xfade.filter"
    script.write_text(";\n".join(fc))
    ffmpeg(*args, "-filter_complex_script", str(script), "-map", f"[{vlab}]", "-map", f"[{alab}]", "-r", str(fps), *INTER,
           "-c:a", "pcm_s16le", "-ar", "48000", str(out))
    for f, _ in files:
        f.unlink(missing_ok=True)
    return out
