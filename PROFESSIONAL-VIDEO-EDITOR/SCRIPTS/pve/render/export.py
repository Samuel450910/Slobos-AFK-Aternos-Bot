"""Final encode: colour grade (LUT + eq), sharpening, grain, vignette, burned captions, motion overlays, codec preset."""
from __future__ import annotations

import math
from pathlib import Path

from ..util import CONFIG, EFFECTS_DIR, FONTS, ffmpeg, load_yaml, log


def presets() -> dict:
    return load_yaml(CONFIG / "export_presets.yaml")


def grade_chain(color: dict) -> list[str]:
    f = []
    lut = EFFECTS_DIR / "luts" / f"{color.get('lut', 'neutral_clean')}.cube"
    if color.get("strength", 0) > 0 and lut.exists():
        f.append(f"split[g0][g1];[g1]lut3d=file='{lut}':interp=tetrahedral[g2];[g0][g2]blend=all_mode=normal:all_opacity={color['strength']:.3f}")
    c, s = color.get("contrast", 1.0), color.get("saturation", 1.0)
    if abs(c - 1) > 1e-3 or abs(s - 1) > 1e-3:
        f.append(f"eq=contrast={c}:saturation={s}")
    if color.get("sharpen", 0) > 0:
        f.append(f"unsharp=5:5:{color['sharpen']:.2f}:5:5:0")
    if color.get("vignette", 0) > 0:
        f.append(f"vignette=angle={0.25 + 0.9 * color['vignette']:.3f}:mode=forward")
    if color.get("grain", 0) > 0:
        f.append(f"noise=c0s={int(color['grain'] * 220)}:c0f=t+u")
    return f


def export(plan: dict, fx_video: Path, mix: Path, ass: Path | None, out: Path, preset_name: str) -> Path:
    pr = presets()[preset_name]
    fps = plan["fps"]
    chain = ["format=yuv444p"] + grade_chain(plan["color"])
    inputs = ["-i", str(fx_video), "-i", str(mix)]
    vlab = "0:v"
    fc = [f"[{vlab}]{','.join(chain)}[g]"]
    vlab = "g"
    for k, mo in enumerate(plan.get("motion_overlays", [])):
        idx = 2 + k
        W, H = plan["canvas"]["w"], plan["canvas"]["h"]
        if mo.get("blend"):
            # opaque texture clips (OVERLAYS/clips: light leaks, fire, particles) are blended, not overlaid:
            # black = no change in "screen"/"lighten"/"addition". Padded with black outside s..e.
            mode = mo["blend"]
            dur = mo["e"] - mo["s"]
            inputs += ["-stream_loop", "-1", "-i", mo["file"]]
            op = mo.get("opacity", 0.8)
            fc.append(f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps},"
                      f"trim=duration={dur:.3f},setpts=PTS-STARTPTS,format=gbrp,"
                      f"fade=t=in:st=0:d={min(0.3, dur / 3):.3f},fade=t=out:st={max(0, dur - min(0.4, dur / 3)):.3f}:d={min(0.4, dur / 3):.3f},"
                      f"tpad=start_duration={mo['s']:.3f}:color=black,tpad=stop=-1:stop_mode=add:color=black[mo{k}];"
                      f"[{vlab}]format=gbrp[bg{k}];"          # blend modes are per-plane: must be RGB, not YUV
                      f"[bg{k}][mo{k}]blend=all_mode={mode}:all_opacity={op}:shortest=1,format=yuv444p[ov{k}]")
            vlab = f"ov{k}"
            continue
        inputs += ["-itsoffset", f"{mo['s']:.3f}", "-i", mo["file"]]
        w = int(W * mo.get("w", 0.6))
        fc.append(f"[{idx}:v]scale={w}:-1[mo{k}];[{vlab}][mo{k}]overlay=x={int(mo.get('x', 0.5) * W - w / 2)}:y={int(mo.get('y', 0.2) * plan['canvas']['h'])}"
                  f":enable='between(t,{mo['s']:.3f},{mo['e']:.3f})':eof_action=pass[ov{k}]")
        vlab = f"ov{k}"
    if ass is not None and ass.exists():
        fc.append(f"[{vlab}]subtitles=filename='{ass}':fontsdir='{FONTS}',format=yuv420p[vout]")
    else:
        fc.append(f"[{vlab}]format=yuv420p[vout]")
    script = out.with_suffix(".filter")
    script.write_text(";\n".join(fc))
    v = ["-c:v", "libx264", "-profile:v", pr.get("profile", "high"), "-level:v", str(pr.get("level", "4.2")), "-crf", str(pr["crf"]),
         "-preset", pr.get("preset", "slow"), "-tune", "film"] if pr["codec"] == "h264" else \
        ["-c:v", "libx265", "-crf", str(pr["crf"]), "-preset", pr.get("preset", "slow"), "-tag:v", "hvc1", "-x265-params", "log-level=error"]
    if pr.get("maxrate"):
        v += ["-maxrate", pr["maxrate"], "-bufsize", pr["bufsize"]]
    ffmpeg(*inputs, "-filter_complex_script", str(script), "-map", "[vout]", "-map", "1:a", *v, "-r", str(fps), "-g", str(int(round(fps * 2))),
           "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", f"{pr.get('audio_kbps', 320)}k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out))
    script.unlink(missing_ok=True)
    log(f"export: {out}")
    return out
