"""render.py PLANO [PLANO...] [--res 720] [--spp 16] [--at .2,.5,.8] [--out dir]  -> EXR (cor + profundidade). Retoma de onde parou."""
import sys, os, time, argparse
ap = argparse.ArgumentParser(); ap.add_argument('shots', nargs='+'); ap.add_argument('--res', type=int, default=720); ap.add_argument('--spp', type=int, default=16); ap.add_argument('--at'); ap.add_argument('--out', default='exr'); ap.add_argument('--nomb', action='store_true'); ap.add_argument('--threads', type=int, default=0); A = ap.parse_args()
import bpy, rb, shots
from rb import W
for name in A.shots:
    sh = shots.SHOTS[name]; N = sh['f1']-sh['f0']; fr = [max(1, min(N, round(float(x)*N))) for x in A.at.split(',')] if A.at else list(range(1, N+1)); od = f'{W}/{A.out}/{name}'; os.makedirs(od, exist_ok=True)
    todo = [f for f in fr if not os.path.exists(f'{od}/{f:04d}.exr') or os.path.getsize(f'{od}/{f:04d}.exr') < 1000]
    if not todo: print(name, 'ja pronto'); continue
    t0 = time.time(); rb.reset(); C = shots.Ctx(sh, fr if A.at else None); sh['fn'](C); s = bpy.context.scene; s.frame_start, s.frame_end = 1, N
    rb.setup(A.res, A.res*16//9, A.spp, mb=bool(sh.get('mb')) and not A.nomb); 
    if A.threads: s.render.threads_mode = 'FIXED'; s.render.threads = A.threads
    vl = s.view_layers[0]; vl.use_pass_mist = True; m = s.world.mist_settings; m.start = 0; m.depth = 400; m.falloff = 'LINEAR'
    i = s.render.image_settings
    try: i.media_type = 'MULTI_LAYER_IMAGE'
    except Exception: pass
    i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'DWAA'; tb = time.time()-t0
    for f in todo:
        t = time.time(); s.frame_set(f); p = f'{od}/{f:04d}.exr'; s.render.filepath = p+'.tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.exr', p); print(f'RB {name} {f}/{N} {time.time()-t:.1f}s (montagem {tb:.0f}s)', flush=True)
