"""posicao da cabeca do Decorar na tela, quadro a quadro -> $RB_WORK/track.json (para a etiqueta de nome e o '!')"""
import sys, os, json, bpy, rb, shots
from rb import W
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wc
p = W+'/track.json'; D = json.load(open(p)) if os.path.exists(p) else {}
for n in sys.argv[1:]:
    sh = shots.SHOTS[n]; rb.reset(); C = shots.Ctx(sh, [1]); sh['fn'](C); s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = 1080, 1920; o = []
    for f in range(1, C.N+1):
        s.frame_set(f); m = bpy.data.objects['D_neck'].matrix_world; a, b = (wc(s, s.camera, m @ Vector((0, 0, z))) for z in (1.95, 0)); o.append([round(a.x*1080, 1), round((1-a.y)*1920, 1), round(abs(b.y-a.y)*1920, 1)])
    D[n] = o; print(n, o[0], o[-1])
json.dump(D, open(p, 'w'))
