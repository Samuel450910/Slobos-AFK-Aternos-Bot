"""Utilidades de cena: materiais, acumulador de geometria e animacao por quadro."""
import bpy, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

W = os.environ.get('RB_WORK', '/tmp/rbwork')          # texturas, rostos, renders
FPS = 24

def srgb(c):
    """hex ou 0-255 -> linear"""
    if isinstance(c, str):
        c = c.lstrip('#'); c = [int(c[i:i+2], 16) for i in (0, 2, 4)]
    c = np.array(c[:3], float) / 255
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _M.clear()

_M = {}
def _new(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b

def studs():
    """tile classico de pinos (1 pino por unidade), com luz e sombra ja desenhadas, como no Roblox"""
    p = W+'/tex/pinos.png'
    if not os.path.exists(p):
        import skia; n = 128; y, x = np.mgrid[0:n, 0:n]/n-.5; r = np.hypot(x, y); lit = np.clip((-x-y)/np.maximum(r, 1e-6)/1.414, -1, 1)
        v = np.full((n, n), .90); v = np.where(np.hypot(x-.045, y-.045) < .335, .74, v); v = np.where(r < .315, .97, v); e = np.exp(-((r-.295)/.022)**2); v = v+e*lit*.20
        b = np.minimum(.5-np.abs(x), .5-np.abs(y)); v = np.where(b < .012, .80, v); g = (np.clip(v, 0, 1)*255).astype(np.uint8); skia.Image.fromarray(np.dstack([g, g, g, np.full_like(g, 255)]), skia.kRGBA_8888_ColorType).save(p, skia.kPNG)
    return p
def mat(name, col='#808080', rough=.5, metal=0, emit=0, ecol=None, grime=0, bump=0, scale=1.0,
        spec=.5, gcol='#1b1a16', coat=0, stud=0):
    """Plastico Roblox com variacao sutil; grime>0 suja (cidade abandonada)."""
    if name in _M: return _M[name]
    m, nt, b = _new(name); grime *= .38; bump = 0; rough = min(rough, .5)          # plastico liso, sem textura realista
    c = srgb(col); N, L = nt.nodes, nt.links
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Base Color'].default_value = (*c, 1)
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*(srgb(ecol) if ecol else c), 1)
        b.inputs['Emission Strength'].default_value = emit
    if grime or bump:
        tc = N.new('ShaderNodeNewGeometry')
        n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = .55 * scale
        n1.inputs['Detail'].default_value = 5; n1.inputs['Roughness'].default_value = .65
        L.new(tc.outputs['Position'], n1.inputs['Vector'])
        if grime:
            r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .38
            r.inputs['From Max'].default_value = .68; r.inputs['To Max'].default_value = grime
            L.new(n1.outputs[0], r.inputs['Value'])
            mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
            mx.inputs['A'].default_value = (*c, 1); mx.inputs['B'].default_value = (*srgb(gcol), 1)
            L.new(r.outputs[0], mx.inputs[0]); L.new(mx.outputs['Result'], b.inputs['Base Color'])
            # os sockets RGBA do Mix tem nomes repetidos; garante os corretos
            for s in mx.inputs:
                if s.type == 'RGBA' and s.name == 'A': s.default_value = (*c, 1)
                if s.type == 'RGBA' and s.name == 'B': s.default_value = (*srgb(gcol), 1)
            for s in mx.outputs:
                if s.type == 'RGBA': L.new(s, b.inputs['Base Color'])
        if bump:
            n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 6 * scale
            n2.inputs['Detail'].default_value = 4
            L.new(tc.outputs['Position'], n2.inputs['Vector'])
            bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
            bp.inputs['Distance'].default_value = .05
            L.new(n2.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if stud:                                                          # pinos: multiplica a cor (projecao em caixa, coordenada do mundo)
        g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/stud,)*3; L.new(g.outputs['Position'], mp.inputs[0])
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(studs(), check_existing=True); t.projection = 'BOX'; t.projection_blend = 0; t.extension = 'REPEAT'; L.new(mp.outputs[0], t.inputs[0])
        q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1; I = [i for i in q.inputs if i.type == 'RGBA']; src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
        if src: L.new(src, I[0])
        else: I[0].default_value = (*c, 1)
        L.new(t.outputs[0], I[1]); L.new([o for o in q.outputs if o.type == 'RGBA'][0], b.inputs['Base Color'])
    _M[name] = m
    return m

def imgmat(name, path, rough=.6, emit=0, alpha=False, sequence=None, spec=.3, ext='EXTEND', interp='Linear'):
    if name in _M: return _M[name]
    m, nt, b = _new(name)
    t = nt.nodes.new('ShaderNodeTexImage'); t.extension = ext; t.interpolation = interp
    t.image = bpy.data.images.load(path, check_existing=True)
    if sequence:
        t.image.source = 'SEQUENCE'; t.image_user.frame_duration = sequence
        t.image_user.frame_start = 1; t.image_user.frame_offset = 0; t.image_user.use_auto_refresh = True
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if emit:
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    else: nt.links.new(t.outputs[0], b.inputs['Base Color'])
    if alpha: nt.links.new(t.outputs[1], b.inputs['Alpha'])
    m['tex'] = t.name
    _M[name] = m
    return m

def glowcone(name, col, strength=.5, power=2.0):
    """Cone de luz volumetrico falso: some para as bordas e para baixo (UV v)."""
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); tr = N.new('ShaderNodeBsdfTransparent')
    ad = N.new('ShaderNodeAddShader'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
    uv = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ')
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = power
    pv = N.new('ShaderNodeMath'); pv.operation = 'POWER'; pv.inputs[1].default_value = 1.7
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = strength; ms.name = 'STR'
    em.inputs[0].default_value = (*srgb(col), 1)
    L.new(lw.outputs['Facing'], inv.inputs[1]); L.new(inv.outputs[0], pw.inputs[0])
    L.new(uv.outputs[0], sp.inputs[0]); L.new(sp.outputs['Y'], pv.inputs[0])
    L.new(pw.outputs[0], mu.inputs[0]); L.new(pv.outputs[0], mu.inputs[1])
    L.new(mu.outputs[0], ms.inputs[0]); L.new(ms.outputs[0], em.inputs[1])
    L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    _M[name] = m
    return m

# ---------- geometria ----------
def _boxT(size, bv):
    sx, sy, sz = [s / 2 for s in size]; bv = min(bv, sx * .98, sy * .98, sz * .98)
    if bv <= 0:
        v = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)])
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return v, f
    v = []; idx = {}
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                for a in range(3):
                    p = [x * (sx - bv), y * (sy - bv), z * (sz - bv)]
                    p[a] = (x * sx, y * sy, z * sz)[a]
                    idx[(x, y, z, a)] = len(v); v.append(p)
    f = []
    def quad(a, s, c):   # c: 4 cantos (u,v)
        o = [i for i in range(3) if i != a]; q = []
        for u, w in c:
            k = [0, 0, 0]; k[a] = s; k[o[0]] = u; k[o[1]] = w
            q.append(idx[(*k, a)])
        return q
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for a in range(3):
        for s in (-1, 1): f.append(quad(a, s, c))
    for a in range(3):   # arestas
        o = [i for i in range(3) if i != a]
        for u in (-1, 1):
            for w in (-1, 1):
                k0 = [0, 0, 0]; k0[o[0]] = u; k0[o[1]] = w
                k1 = list(k0); k0[a] = -1; k1[a] = 1
                f.append([idx[(*k0, o[0])], idx[(*k1, o[0])], idx[(*k1, o[1])], idx[(*k0, o[1])]])
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1): f.append([idx[(x, y, z, a)] for a in range(3)])
    v = np.array(v); g = []
    for q in f:          # orienta para fora
        p = v[q]; n = np.cross(p[1] - p[0], p[2] - p[0])
        g.append(tuple(q) if n @ p.mean(0) > 0 else tuple(q[::-1]))
    return v, g

_rb = {}
def rboxT(size, bv, seg=3):
    """caixa com cantos realmente arredondados"""
    k = (tuple(np.round(size, 4)), round(bv, 4), seg)
    if k not in _rb:
        import bmesh
        v, f = _boxT(size, 0); bm = bmesh.new(); vs = [bm.verts.new(p) for p in v]
        for q in f: bm.faces.new([vs[i] for i in q])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=min(bv, min(size)*.49), segments=seg, affect='EDGES', profile=.5)
        bm.verts.index_update(); _rb[k] = (np.array([q.co[:] for q in bm.verts]), [tuple(x.index for x in q.verts) for q in bm.faces]); bm.free()
    return _rb[k]

def rotm(rx=0, ry=0, rz=0):
    return np.array(Euler((rx, ry, rz)).to_matrix())

class Acc:
    """Acumula muitas primitivas em um unico objeto (rapido para o Cycles)."""
    def __init__(s): s.v = []; s.f = []; s.m = []; s.mats = []; s.n = 0; s.sm = []; s.xf = [np.eye(4)]
    def push(s, loc=(0, 0, 0), rz=0, sc=1, M=None):
        T = np.eye(4); T[:3, :3] = rotm(rz=rz) * sc; T[:3, 3] = loc
        if M is not None: T = np.array(M)
        s.xf.append(s.xf[-1] @ T)
    def pop(s): s.xf.pop()
    def add(s, v, f, m, smooth=False):
        T = s.xf[-1]; v = np.asarray(v, float) @ T[:3, :3].T + T[:3, 3]
        if m not in s.mats: s.mats.append(m)
        mi = s.mats.index(m)
        s.v.append(v); s.f += [tuple(i + s.n for i in q) for q in f]
        s.m += [mi] * len(f); s.sm += [smooth] * len(f); s.n += len(v)
    def box(s, c, size, m, bv=.04, r=(0, 0, 0)):
        v, f = _boxT(size, bv); s.add(v @ rotm(*r).T + np.array(c, float), f, m)
    def rbox(s, c, size, m, bv=.1, r=(0, 0, 0), seg=4):
        v, f = rboxT(size, bv, seg); s.add(v @ rotm(*r).T + np.array(c, float), f, m)
    def cyl(s, a, b, r0, m, r1=None, n=12, smooth=True, cap=True):
        a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1
        d = b - a; L = np.linalg.norm(d); d = d / L
        u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u)
        t = np.linspace(0, 2 * np.pi, n, endpoint=False); ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w
        v = np.vstack([a + ring * r0, b + ring * r1])
        s.add(v, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], m, smooth)
        if cap: s.add(v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))], m)
    def gable(s, c, size, m, over=0, axis='x'):
        """telhado de duas aguas; cumeeira ao longo de axis"""
        lx, ly, h = size[0] / 2 + over, size[1] / 2 + over, size[2]
        if axis == 'x': v = [(-lx, -ly, 0), (lx, -ly, 0), (lx, ly, 0), (-lx, ly, 0), (-lx, 0, h), (lx, 0, h)]; f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (3, 2, 1, 0)]
        else: v = [(-lx, -ly, 0), (lx, -ly, 0), (lx, ly, 0), (-lx, ly, 0), (0, -ly, h), (0, ly, h)]; f = [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (3, 2, 1, 0)]
        s.add(np.array(v, float) + np.array(c, float), f, m)
    def blob(s, c, r, m, seed=0, amp=.12, sub=3, sq=(1, 1, 1)):
        v, f = ico(sub); rg = np.random.default_rng(seed); k = rg.normal(size=(5, 3)) * 2.2; ph = rg.random(5) * 6
        d = 1 + amp * sum(np.sin(v @ k[i] + ph[i]) for i in range(5)) / 2
        s.add(v * d[:, None] * r * np.array(sq) + np.array(c, float), f, m, True)
    def obj(s, name, parent=None, coll=None):
        me = bpy.data.meshes.new(name)
        v = np.vstack(s.v) if s.v else np.zeros((0, 3))
        me.from_pydata(v.tolist(), [], s.f)
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', np.array(s.m, np.int32))
        me.polygons.foreach_set('use_smooth', np.array(s.sm, bool)); me.update()
        o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
        if parent: o.parent = parent
        return o

_ico = {}
def ico(sub):
    if sub in _ico: return _ico[sub]
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    v = np.array([x.co[:] for x in bm.verts]); f = [tuple(q.index for q in p.verts) for p in bm.faces]; bm.free()
    _ico[sub] = (v, f); return v, f

def meshobj(name, v, f, m, uv=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(i) for i in q) for q in f])
    if m: me.materials.append(m)
    if uv is not None:
        l = me.uv_layers.new(name='UVMap'); li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
        l.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth)); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def quadimg(name, c, w, h, m, rx=math.pi / 2, rz=0, parent=None):
    """placa com imagem; rx=90 fica em pe olhando para -Y"""
    o = meshobj(name, [(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [(0, 1, 2, 3)], m,
                uv=[(0, 0), (1, 0), (1, 1), (0, 1)], parent=parent)
    o.location = c; o.rotation_euler = (rx, 0, rz); return o

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if parent: o.parent = parent
    return o

def light(kind, name, loc, energy, col='#ffffff', size=.5, rot=None, target=None, spot=None, blend=.5, sy=None):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = srgb(col)
    if kind == 'SUN': l.angle = size
    elif kind == 'AREA':
        l.size = size
        if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size = spot or 1; l.spot_blend = blend
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    if target is not None: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if rot: o.rotation_euler = rot
    return o

def lightcone(name, top, h, r0, r1, col, strength):
    n = 40; t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = [(np.cos(a) * r0, np.sin(a) * r0, 0) for a in t] + [(np.cos(a) * r1, np.sin(a) * r1, -h) for a in t]
    uv = [(0, 1)] * n + [(0, 0)] * n
    o = meshobj(name, v, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], glowcone('cone_' + name, col, strength), uv, True)
    o.location = top; o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    return o

# ---------- animacao ----------
def smooth(x, a=0., b=1.):
    x = min(1, max(0, (x - a) / (b - a) if b != a else float(x >= b))); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def vlerp(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))
def ease_out(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def keys(t, ks, sm=True):
    """interpola [(t,valor|tupla)...]"""
    if t <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t <= b:
            u = (t - a) / (b - a) if b > a else 1
            if sm: u = u * u * (3 - 2 * u)
            return vlerp(va, vb, u) if isinstance(va, (tuple, list)) else lerp(va, vb, u)
    return ks[-1][1]
def nz(t, seed=0):
    """ruido suave -1..1"""
    return (math.sin(t * 1.7 + seed * 12.9) + math.sin(t * 2.9 + seed * 7.3) * .6 + math.sin(t * 5.3 + seed * 3.1) * .3) / 1.9

class Cam:
    def __init__(s):
        d = bpy.data.cameras.new('cam'); s.o = bpy.data.objects.new('cam', d); s.d = d
        bpy.context.scene.collection.objects.link(s.o); bpy.context.scene.camera = s.o
        d.sensor_fit = 'VERTICAL'; d.sensor_height = 36; d.clip_end = 900; d.clip_start = .05
        s.o.rotation_mode = 'QUATERNION'; s.q = None
    def set(s, f, pos, tgt, lens=35, roll=0, shake=0, t=0, focus=None, fstop=None):
        p = Vector(pos); g = Vector(tgt)
        if shake:
            p += Vector((nz(t * 1.1, 1), nz(t * 1.3, 2), nz(t * 1.2, 3))) * shake * .5
            g += Vector((nz(t * 1.6, 4), nz(t * 1.4, 5), nz(t * 1.9, 6))) * shake
        q = (g - p).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
        if s.q and s.q.dot(q) < 0: q = -q
        s.q = q.copy(); s.o.location = p; s.o.rotation_quaternion = q; s.d.lens = lens
        s.o.keyframe_insert('location', frame=f); s.o.keyframe_insert('rotation_quaternion', frame=f); s.d.keyframe_insert('lens', frame=f)
        if fstop:
            s.d.dof.use_dof = True; s.d.dof.aperture_fstop = fstop
            s.d.dof.focus_distance = focus if focus else (g - p).length; s.d.dof.keyframe_insert('focus_distance', frame=f)

def key(o, f, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert('scale', frame=f)

def keyval(idb, path, f, v):
    setattr(idb, path, v); idb.keyframe_insert(path, frame=f)

def world(top, mid, low, strength=1.0, clouds=0, ccol='#ffffff'):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    if w.node_tree is None: w.use_nodes = True
    nt = w.node_tree; N, L = nt.nodes, nt.links; N.clear()
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = .0; e[0].color = (*srgb(low), 1); e[1].position = .65; e[1].color = (*srgb(top), 1)
    x = e.new(.12); x.color = (*srgb(mid), 1)
    L.new(sp.outputs['Z'], cr.inputs[0]); src = cr.outputs[0]
    if clouds:
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, 1.6, 5)
        L.new(tc.outputs['Generated'], mp.inputs[0]); n = N.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 7; n.inputs['Roughness'].default_value = .55
        L.new(mp.outputs[0], n.inputs['Vector']); r = N.new('ShaderNodeMapRange')
        r.inputs['From Min'].default_value = .5; r.inputs['From Max'].default_value = .72; r.inputs['To Max'].default_value = clouds
        L.new(n.outputs[0], r.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L.new(r.outputs[0], mx.inputs[0])
        A = [i for i in mx.inputs if i.type == 'RGBA']; L.new(src, A[0]); A[1].default_value = (*srgb(ccol), 1)
        src = [o for o in mx.outputs if o.type == 'RGBA'][0]
    L.new(src, bg.inputs[0]); L.new(bg.outputs[0], out.inputs[0])
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 256
    return bg

def setup(w=720, h=1280, spp=16, mb=False, bounces=3):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles
    s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100; s.render.fps = FPS
    c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.adaptive_min_samples = max(3, spp // 3)
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = bounces; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 12
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12
    c.blur_glossy = 1; c.use_light_tree = False; c.seed = 0
    s.render.use_persistent_data = True; s.render.use_motion_blur = mb; s.render.motion_blur_shutter = .45
    s.view_settings.view_transform = 'Standard'
