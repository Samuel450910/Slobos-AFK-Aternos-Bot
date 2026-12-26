"""O INVERTIDO: criatura alta, magra e distorcida. Malha por campo de distancia + esqueleto com IK proprio."""
import math, os
import numpy as np, bpy
from mathutils import Matrix, Vector, Quaternion
from rb import *

# repouso: em pe, olhando para -Y, z para cima. ~12 unidades de altura
def _rest():
    B = {}
    B['pelvis'] = ((0, 0, 5.7), (0, -.05, 6.5)); B['spine'] = ((0, -.05, 6.5), (0, -.22, 7.7)); B['chest'] = ((0, -.22, 7.7), (0, .0, 9.1))
    B['neck'] = ((0, .0, 9.1), (0, -.35, 10.1)); B['head'] = ((0, -.35, 10.1), (0, -.55, 11.9)); B['jaw'] = ((0, -.45, 10.35), (0, -.95, 9.55))
    for s, k in ((1, 'L'), (-1, 'R')):
        B['ua'+k] = ((s*.80, .05, 8.85), (s*1.45, .25, 6.05)); B['fa'+k] = ((s*1.45, .25, 6.05), (s*1.65, -.15, 2.95)); B['ha'+k] = ((s*1.65, -.15, 2.95), (s*1.68, -.28, 2.25))
        for i in range(4):
            u = (i-1.5); p0 = np.array([s*1.68+u*.17, -.28-.05*abs(u), 2.25]); d1 = np.array([u*.16, -.10, -.74+.06*abs(u)]); d2 = np.array([u*.03, -.30, -.60])
            if i == (0 if s > 0 else 3): p0 = np.array([s*1.50, -.32, 2.60]); d1 = np.array([-s*.28, -.22, -.42]); d2 = np.array([-s*.02, -.26, -.36])
            B[f'f{i}a'+k] = (tuple(p0), tuple(p0+d1)); B[f'f{i}b'+k] = (tuple(p0+d1), tuple(p0+d1+d2))
        B['th'+k] = ((s*.42, 0, 5.8), (s*.62, -.28, 3.05)); B['shn'+k] = ((s*.62, -.28, 3.05), (s*.60, .22, .42)); B['ft'+k] = ((s*.60, .22, .42), (s*.62, -.38, .14))
        for i in range(3):
            u = i-1; p0 = np.array([s*.62+u*.13, -.38, .14]); B[f't{i}'+k] = (tuple(p0), tuple(p0+np.array([u*.20, -.62, -.06])))
    return B
REST = _rest()
PAR = {'spine': 'pelvis', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head'}
for k in 'LR':
    PAR.update({'ua'+k: 'chest', 'fa'+k: 'ua'+k, 'ha'+k: 'fa'+k, 'th'+k: 'pelvis', 'shn'+k: 'th'+k, 'ft'+k: 'shn'+k})
    PAR.update({f'f{i}a'+k: 'ha'+k for i in range(4)}); PAR.update({f'f{i}b'+k: f'f{i}a'+k for i in range(4)}); PAR.update({f't{i}'+k: 'ft'+k for i in range(3)})
R = {'pelvis': (.40, .30), 'spine': (.25, .33), 'chest': (.50, .30), 'neck': (.17, .15), 'jaw': (.24, .10)}
for k in 'LR':
    R.update({'ua'+k: (.21, .15), 'fa'+k: (.19, .11), 'ha'+k: (.13, .22), 'th'+k: (.29, .17), 'shn'+k: (.20, .10), 'ft'+k: (.13, .15)})
    R.update({f'f{i}a'+k: (.075, .06) for i in range(4)}); R.update({f'f{i}b'+k: (.062, .012) for i in range(4)}); R.update({f't{i}'+k: (.075, .014) for i in range(3)})

def _build(path):
    from skimage import measure
    h = .032; lo = np.array([-2.7, -1.75, -.2]); hi = np.array([2.7, 1.2, 12.5]); n = np.ceil((hi-lo)/h).astype(int)
    F = np.full(n, 9., np.float32); ax = [lo[i]+np.arange(n[i])*h for i in range(3)]
    def region(a, b, pad):
        a, b = np.minimum(a, b)-pad, np.maximum(a, b)+pad
        i0 = np.clip(((a-lo)/h).astype(int), 0, n-1); i1 = np.clip(((b-lo)/h).astype(int)+2, 1, n)
        g = np.meshgrid(*[ax[i][i0[i]:i1[i]] for i in range(3)], indexing='ij'); return tuple(slice(i0[i], i1[i]) for i in range(3)), g
    def smin(a, b, k): q = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-q)+a*q-k*q*(1-q)
    def seg(a, b, r0, r1, k=.12, sq=(1, 1, 1), rib=0, knot=0, sub=False):
        a, b = np.array(a, float), np.array(b, float); sl, g = region(a, b, max(r0, r1)*max(1/np.array(sq))+.35)
        P = np.stack(g, -1); d = b-a; t = np.clip(((P-a)@d)/(d@d), 0, 1); v = (P-a-t[..., None]*d)*np.array(sq); L = np.linalg.norm(v, axis=-1)
        r = r0+(r1-r0)*t
        if knot: r = r+knot*np.exp(-((t-.0)/.10)**2)+knot*.8*np.exp(-((t-1)/.10)**2)-knot*.35*np.sin(np.pi*t)
        ang = np.arctan2(v[..., 1], v[..., 0]); r = r+.018*np.sin(ang*3+t*9+a[0]*5)+.010*np.sin(ang*7-t*13)     # tendoes torcidos
        if rib: r = r+rib*np.sin(P[..., 2]*13+np.abs(P[..., 0])*3)*np.clip(1-np.abs(v[..., 1])/.6, 0, 1)
        D = (L-r).astype(np.float32); F[sl] = np.maximum(F[sl], -D) if sub else smin(F[sl], D, k)
    J = REST
    seg(*J['pelvis'], .34, .20, .25, (.72, 1.1, 1)); seg((-.42, 0, 5.85), (.42, 0, 5.85), .20, .20, .22)
    seg(*J['spine'], .21, .27, .25, (.8, 1.05, 1), rib=.02)
    seg((0, -.20, 7.6), (0, -.06, 8.9), .40, .50, .25, (.62, 1.05, 1), rib=.045); seg((-.85, .05, 8.9), (.85, .05, 8.9), .20, .20, .28)
    for z in np.linspace(6.2, 9.4, 13): seg((0, .26-.10*math.sin((z-6)*.9), z), (0, .40-.10*math.sin((z-6)*.9), z+.05), .075, .03, .08)   # vertebras
    seg(*J['neck'], .19, .16, .2, knot=.03)
    # cranio humano deformado: testa alta e torta, orbitas fundas, boca rasgada ate o peito
    def ball(c, r, k=.15, sub=False):
        c = np.array(c, float); r = np.array(r, float); sl, g = region(c, c, max(r)+.4); P = (np.stack(g, -1)-c)/r; q = np.linalg.norm(P, axis=-1)
        D = ((q-1)*min(r)).astype(np.float32); F[sl] = (np.maximum(F[sl], -smin(D, D, .001)) if sub else smin(F[sl], D, k))
    ball((0, -.34, 11.18), (.47, .56, .60)); ball((.10, -.08, 11.62), (.40, .50, .46), .25); ball((.24, .14, 11.98), (.20, .26, .30), .3)
    seg((-.34, -.70, 11.34), (.34, -.72, 11.30), .10, .10, .12)                      # testa
    for sx in (-1, 1): seg((sx*.36, -.66, 10.92), (sx*.18, -.84, 10.72), .10, .08, .12)   # macas do rosto
    seg((-.20, -.66, 10.62), (.20, -.66, 10.62), .20, .20, .12)
    for sx in (-1, 1): seg((sx*.36, -.44, 10.75), (sx*.25, -.84, 9.62), .085, .07, .10)   # tendoes da mandibula
    seg((-.25, -.86, 9.60), (.25, -.86, 9.56), .115, .115, .10); seg((0, -.98, 9.56), (.02, -1.0, 9.36), .08, .03, .08)
    seg((0, -.40, 10.6), (0, -.55, 9.75), .13, .20, .12)                             # fundo da garganta
    ball((0, -.86, 10.12), (.20, .26, .36), .03, True)
    for sx in (-1, 1): ball((sx*.205, -.86, 11.06), (.150, .20, .125), .03, True)
    ball((0, -.93, 10.80), (.05, .07, .08), .02, True)
    for i, x in enumerate(np.linspace(-.17, .17, 7)):
        seg((x, -.80, 10.50), (x*.95, -.90, 10.22+.07*(i % 2)), .036, .010, .02); seg((x*1.05, -.93, 9.66), (x, -.96, 9.90-.06*(i % 2)), .034, .010, .02)
    for k in 'LR':
        for b, kn in (('ua', .05), ('fa', .045), ('th', .05), ('shn', .05), ('ha', 0), ('ft', 0)): seg(*J[b+k], *R[b+k], .14, knot=kn)
        for i in range(4): seg(*J[f'f{i}a'+k], .075, .058, .05, knot=.018); seg(*J[f'f{i}b'+k], .062, .010, .04)
        for i in range(3): seg(*J[f't{i}'+k], .078, .010, .05, knot=.012)
    rg = np.random.default_rng(5)                                                    # fiapos pendurados
    for b, m in [('uaL', 2), ('uaR', 2), ('faL', 3), ('faR', 3), ('thL', 2), ('thR', 2), ('pelvis', 5), ('chest', 3)]:
        a0, b0 = map(np.array, J[b])
        for _ in range(m):
            p = a0+(b0-a0)*rg.uniform(.1, .95)+np.array([rg.uniform(-.2, .2)*(b in ('pelvis', 'chest'))*2, rg.uniform(-.06, .06), 0]); ln = rg.uniform(.35, .95)
            seg(p, p+np.array([rg.uniform(-.06, .06), rg.uniform(-.05, .14), -ln]), .062, .008, .10)
    V, Fc, _, _ = measure.marching_cubes(F, 0, spacing=(h,)*3); V = V+lo; Fc = Fc[:, ::-1]
    # pesos por distancia ao osso (so cadeia vizinha)
    names = list(REST); W = np.zeros((len(V), len(names)), np.float32)
    for i, b in enumerate(names):
        a0, b0 = map(np.array, REST[b]); d = b0-a0; t = np.clip(((V-a0)@d)/(d@d), 0, 1); L = np.linalg.norm(V-a0-t[:, None]*d, axis=1); W[:, i] = 1/(np.maximum(L-.4*R.get(b, (.3, .3))[0], .02)**3)
    ih = names.index('head'); ij = names.index('jaw'); top = V[:, 2] > 10.42; W[top, ij] = 0
    jw = (V[:, 2] < 10.05) & (V[:, 1] < -.62) & (V[:, 2] > 9.2); W[jw] = 0; W[jw, ij] = 1
    W[V[:, 2] > 10.42] *= (np.arange(len(names)) == ih)
    ix = np.argsort(-W, 1)[:, :3]; w = np.take_along_axis(W, ix, 1); w /= w.sum(1, keepdims=True)
    np.savez_compressed(path, V=V.astype(np.float32), F=Fc.astype(np.int32), ix=ix.astype(np.int16), w=w, names=names)

def _black():
    m = mat('inv', '#070708', .32, spec=.6, coat=.35)
    nt = m.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 7; n.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], n.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .06; L.new(n.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    r = N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = .16; r.inputs['To Max'].default_value = .62; L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs['Roughness'])
    return m

ROLLC = .45
class Invertido:
    """pose por quadro: resolve IK em mundo e grava matrizes dos ossos"""
    def __init__(s, cache):
        if not os.path.exists(cache): _build(cache)
        d = np.load(cache); names = [str(n) for n in d['names']]
        arm = bpy.data.armatures.new('inv'); s.o = bpy.data.objects.new('Invertido', arm); bpy.context.scene.collection.objects.link(s.o)
        bpy.context.view_layer.objects.active = s.o; bpy.ops.object.mode_set(mode='EDIT')
        for n in names:
            e = arm.edit_bones.new(n); e.head, e.tail = REST[n]; e.roll = 0
        bpy.ops.object.mode_set(mode='OBJECT')
        me = bpy.data.meshes.new('inv'); me.from_pydata(d['V'].tolist(), [], d['F'].tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(d['F']), bool)); me.materials.append(_black())
        b = s.b = bpy.data.objects.new('InvMesh', me); bpy.context.scene.collection.objects.link(b); b.parent = s.o
        vg = [b.vertex_groups.new(name=n) for n in names]
        for j in range(3):
            q = np.round(d['w'][:, j]*20).astype(int)
            for bi in np.unique(d['ix'][:, j]):
                for lv in range(1, 21):
                    I = np.nonzero((d['ix'][:, j] == bi) & (q == lv))[0]
                    if len(I): vg[bi].add(I.tolist(), lv/20, 'ADD')
        md = b.modifiers.new('a', 'ARMATURE'); md.object = s.o
        s.rest = {n: arm.bones[n].matrix_local.copy() for n in names}; s.names = names
        for p in s.o.pose.bones: p.rotation_mode = 'QUATERNION'
        # olhos pequenos e brilhantes
        s.eyemat = mat('inveye', '#ffffff', .3, emit=26, ecol='#f4fbff'); s.eyes = []
        a = Acc()
        for sx in (-1, 1): a.blob((sx*.205, -.74, 11.06), .060, s.eyemat, amp=0, sub=2, sq=(1.1, .7, .9))
        ey = a.obj('InvEyes', s.o); vg = ey.vertex_groups.new(name='head'); vg.add(list(range(len(ey.data.vertices))), 1, 'ADD'); md = ey.modifiers.new('a', 'ARMATURE'); md.object = s.o
        ey.visible_diffuse = ey.visible_glossy = False
        s.ey = ey; s.prev = {}; s.dr = []; rg = np.random.default_rng(9)      # fios de gosma: sempre pendem na vertical do mundo
        for i, bn in enumerate(['faL', 'faL', 'faL', 'faR', 'faR', 'faR', 'uaL', 'uaL', 'uaR', 'uaR', 'chest', 'chest', 'chest', 'spine', 'spine', 'pelvis', 'pelvis', 'pelvis', 'thL', 'thL', 'thR', 'thR', 'shnL', 'shnR', 'head', 'jaw', 'jaw', 'haL', 'haR']):
            a0, b0 = map(np.array, REST[bn]); u = rg.uniform(.08, .95); p = a0+(b0-a0)*u; ln = rg.uniform(.5, 1.9)*(.6 if bn in ('head', 'haL', 'haR') else 1); r = rg.uniform(.035, .075)
            if bn in ('chest', 'spine', 'pelvis'): p = p+np.array([rg.uniform(-.35, .35), rg.uniform(-.1, .2), 0])
            q = Acc(); zz = np.linspace(0, 1, 6); rr = r*np.array([1.5, .75, .5, .36, .30, .02])
            for z0, z1, r0, r1 in zip(zz, zz[1:], rr, rr[1:]): q.cyl((0, 0, -z0*ln), (0, 0, -z1*ln), r0, s.b.data.materials[0], r1, 7, cap=False)
            q.blob((0, 0, -ln*.93), r*.62, s.b.data.materials[0], amp=0, sub=1, sq=(1, 1, 1.7)); o = q.obj('drip%d' % i); s.dr.append((o, bn, Vector(p), i))
    def show(s, f, on):
        for o in [s.b, s.ey]+[d[0] for d in s.dr]: o.hide_render = not on; o.keyframe_insert('hide_render', frame=f)
    def pose(s, f, M, spine=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=0, limbs=None, poles=None, curl=.0, look=None):
        """M: matriz 4x4 (mundo) da pelve: colunas = direita, frente(-Y local), cima do corpo.
        limbs: 'aL','aR','lL','lR' -> alvo da mao/pe no mundo. poles: direcao do cotovelo/joelho.
        hN: normal da superficie por membro em limbs[k+'n']"""
        rs = s.rest; W = {}; limbs = limbs or {}; poles = poles or {}
        P0 = Vector(REST['pelvis'][0]); T = M @ Matrix.Translation(-P0)          # corpo todo levado pela pelve
        def fk(n, r=(0, 0, 0), roll=0):
            """rotacao extra em torno da cabeca do osso, nos eixos do corpo em repouso"""
            p = PAR.get(n); base = W[p] if p else T; h = Vector(REST[n][0])
            W[n] = base @ Matrix.Translation(h) @ Euler([math.radians(x) for x in r], 'ZXY').to_matrix().to_4x4() @ Matrix.Translation(-h)
            if roll: c = h+(Vector(REST[n][1])-h)*ROLLC; W[n] = W[n] @ Matrix.Translation(c) @ Matrix.Rotation(math.radians(roll), 4, 'Y') @ Matrix.Translation(-c)   # gira no eixo do olhar
        fk('pelvis'); fk('spine', [x*.5 for x in spine]); fk('chest', [x*.5 for x in spine]); fk('neck', neck); fk('head', head[:3], head[3] if len(head) > 3 else 0)
        if look:                                                                  # look=(ponto, peso, rolagem): encara um ponto do mundo
            h = Vector(REST['head'][0]); H = W['head'] @ h; dv = (Vector(look[0])-H).normalized(); up = Vector((0, 0, 1)); up = (up-dv*up.dot(dv)).normalized(); yy = -dv; xx = yy.cross(up); R3 = Matrix((xx, yy, up)).transposed() @ Matrix.Rotation(math.radians(look[2]), 3, 'Y')
            q = W['head'].to_quaternion().slerp(R3.to_quaternion(), look[1]); W['head'] = Matrix.Translation(H) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h)
        fk('jaw', (jaw, 0, 0))
        def ik(a, b, c, tgt, pole, tipdir=None):
            p = PAR[a]; A = W[p] @ Vector(REST[a][0]); l1 = (Vector(REST[a][1])-Vector(REST[a][0])).length; l2 = (Vector(REST[b][1])-Vector(REST[b][0])).length
            G = Vector(tgt); d = G-A; L = min(max(d.length, abs(l1-l2)+.05), (l1+l2)*.998); d.normalize(); G = A+d*L
            pl = Vector(pole); pl = (pl-d*pl.dot(d)); pl = pl.normalized() if pl.length > 1e-4 else d.orthogonal().normalized()
            ca = (l1*l1+L*L-l2*l2)/(2*l1*L); x = l1*ca; y = l1*math.sqrt(max(0, 1-ca*ca)); K = A+d*x+pl*y
            for n, h, t in ((a, A, K), (b, K, G)):
                r0 = Vector(REST[n][1])-Vector(REST[n][0]); v = (W[p].to_3x3() @ r0)
                q = v.rotation_difference(t-h).to_matrix().to_4x4(); R3 = q @ W[p].to_3x3().to_4x4()
                W[n] = Matrix.Translation(h) @ R3 @ Matrix.Translation(-Vector(REST[n][0]))
            r0 = Vector(REST[c][1])-Vector(REST[c][0]); base = W[b].to_3x3()
            if tipdir is not None:
                q = (base @ r0).rotation_difference(Vector(tipdir)).to_matrix(); base = q @ base
            W[c] = Matrix.Translation(G) @ base.to_4x4() @ Matrix.Translation(-Vector(REST[c][0]))
        for k in 'LR':
            for g, a, b, c in (('a', 'ua', 'fa', 'ha'), ('l', 'th', 'shn', 'ft')):
                key_ = g+k
                if key_ in limbs: ik(a+k, b+k, c+k, limbs[key_], poles.get(key_, (0, 1, 0)), limbs.get(key_+'d'))
                else: fk(a+k); fk(b+k); fk(c+k)
            for i in range(4): fk(f'f{i}a'+k, (curl*-35, 0, 0)); fk(f'f{i}b'+k, (curl*-55, 0, 0))
            for i in range(3): fk(f't{i}'+k)
        for n in s.names:                                    # grava em ordem pai->filho (ossos sem parent: matriz direta)
            pb = s.o.pose.bones[n]; m = rs[n].inverted() @ W[n] @ rs[n]; q = m.to_quaternion()
            if n in s.prev and s.prev[n].dot(q) < 0: q = -q
            s.prev[n] = q; pb.location = m.to_translation(); pb.rotation_quaternion = q
            pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f)
        s.W = W
        for o, bn, p, i in s.dr: key(o, f, W[bn] @ p, (.10*nz(f*.13, i), .10*nz(f*.11, i+40), 0))
        return W
    def headpos(s): return s.W['head'] @ Vector((0, -.7, 10.9))

def frame(pos, fwd, up):
    """matriz da pelve: corpo 'em pe' segue up; olhando para fwd (-Y local)"""
    u = Vector(up).normalized(); f = Vector(fwd); f = (f-u*f.dot(u)).normalized(); y = -f; x = y.cross(u).normalized()
    m = Matrix((x, y, u)).transposed().to_4x4(); m.translation = Vector(pos); return m

def crawl(inv, f, s, path, stride=5.2, height=1.25, body=.0, head=(0, 0, 0), neck=(0, 0, 0), jaw=10, lift=1.0, wide=1.0, over=None, ok=1., look=None):
    """engatinhar sobre qualquer superficie. path(s)->(ponto, tangente, normal). mao/pe ficam plantados no apoio."""
    p, T, N = [Vector(v) for v in path(s)]; T.normalize(); N.normalize(); S = T.cross(N).normalized()
    home = {'aL': (2.6, 1.9), 'aR': (2.6, -1.9), 'lL': (-2.0, 1.7), 'lR': (-2.0, -1.7)}; off = {'aL': 0, 'lR': .08, 'aR': .5, 'lL': .58}
    limbs = {}; poles = {}; bob = 0
    for k, (hf, hs) in home.items():
        u = s/stride+off[k]; n = math.floor(u); fr = u-n
        def plant(m):
            c, tt, nn = [Vector(v) for v in path((m-off[k]+.32)*stride)]; tt.normalize(); nn.normalize(); q = tt.cross(nn).normalized()
            c2, t2, n2 = [Vector(v) for v in path((m-off[k]+.32)*stride+hf)]
            side = 1 if k[1] == 'L' else -1
            return c2+q*(-hs*wide), n2.normalized()
        a, na = plant(n); b, nb = plant(n+1); sw = min(1, max(0, (fr-.60)/.40)); e = sw*sw*(3-2*sw)
        nn = na.lerp(nb, e).normalized(); limbs[k] = a.lerp(b, e)+nn*(math.sin(math.pi*sw)*lift+(.30 if k[0] == 'a' else .22)); bob += math.sin(math.pi*sw)*.12
        poles[k] = nn*1.6+(S*-(1 if k[1] == 'L' else -1))*1.3+(T*(-.3 if k[0] == 'a' else .5)); limbs[k+'d'] = (T*(1 if k[0] == 'a' else .9)-nn*.35)+S*(-.35 if k[1] == 'L' else .35)
    for k, tv in (over or {}).items():                       # membro com alvo proprio (ex.: braco na fresta)
        if k[-1] == 'p': poles[k[:-1]] = Vector(poles[k[:-1]]).lerp(tv, ok)
        else: limbs[k] = Vector(limbs[k]).lerp(tv, ok)
    # corpo paralelo a superficie: "cima" do corpo = tangente, barriga (-Y local) voltada para a superficie
    sway = math.sin(2*math.pi*s/stride)
    M = frame(p-T*1.7+N*(height+bob*.5), -N, T+S*sway*.12)
    W = inv.pose(f, M, spine=(-10, sway*9, sway*7), neck=(neck[0]-45, neck[1], neck[2]), head=(head[0]-35, *head[1:]), jaw=jaw, limbs=limbs, poles=poles, curl=.15, look=look)
    return M
