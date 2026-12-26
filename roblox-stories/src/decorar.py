"""DECORAR: avatar fiel a referencia, rig por articulacoes (R15) e ciclos de movimento."""
import math, os
import numpy as np, bpy, skia
from rb import *
from rb import _boxT

SKIN = '#e6e6e9'
def textures(d):
    os.makedirs(d, exist_ok=True)
    rg = np.random.default_rng(3)
    # cabelo "bacon": faixas claras/escuras ao longo da mecha
    h, w = 512, 256; x = np.linspace(0, 1, w)
    base = np.array([172, 84, 14.]); hi = np.array([250, 186, 62.]); lo = np.array([92, 34, 4.])
    k = .5 + .5*np.sin(x*2*np.pi*3.0 + .6) ; k2 = .5 + .5*np.sin(x*2*np.pi*5 + 2)
    yy = np.linspace(0, 1, h)[:, None]
    wob = .5 + .5*np.sin(x[None]*19 + yy*5)
    v = np.clip(.62*k[None]**2 + .25*k2[None]*wob, 0, 1)*(.45 + .55*np.sin(np.pi*np.clip(yy*1.15, 0, 1)))
    im = base + (hi-base)*v[..., None]; dk = np.clip((.5 + .5*np.cos(x*2*np.pi*3.0 + .6))**6, 0, 1)[None, :, None]*.75
    im = im*(1-dk) + lo*dk; im += rg.normal(size=(h, w, 1))*2.5
    im = im*(.62 + .38*np.clip(yy*4, 0, 1))[..., None]
    skia.Image.fromarray(np.dstack([np.clip(im, 0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)]), skia.kRGBA_8888_ColorType).save(d+'/hair.png', skia.kPNG)
    # jeans verde-escuro
    n = 512; g = rg.random((n, n)); u, vv = np.meshgrid(np.arange(n), np.arange(n))
    tw = .5 + .5*np.sin((u + vv)*.9); g = (g*.65 + tw*.35)
    g2 = np.kron(rg.random((n//16, n//16)), np.ones((16, 16))); import cv2
    g2 = cv2.GaussianBlur(g2, (0, 0), 14); g2 = (g2-g2.min())/np.ptp(g2)
    c0, c1 = np.array([12, 19, 18.]), np.array([84, 112, 100.])
    im = c0 + (c1-c0)*(np.clip(g*1.15-.25, 0, 1)*(.55+.6*g2))[..., None]
    skia.Image.fromarray(np.dstack([np.clip(im, 0, 255).astype(np.uint8), np.full((n, n), 255, np.uint8)]), skia.kRGBA_8888_ColorType).save(d+'/jeans.png', skia.kPNG)
    # camiseta azul com a moto
    sf = skia.Surface(400, 900); c = sf.getCanvas()
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 900)], [skia.Color(22, 100, 172), skia.Color(9, 82, 158)])))
    P = skia.Paint(AntiAlias=True, Color=skia.Color(9, 24, 44)); L = lambda w: skia.Paint(AntiAlias=True, Color=skia.Color(9, 24, 44), Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap)
    c.save(); c.translate(200, 300); c.rotate(14); c.scale(1.28, 1.28)
    for wx, wy, r in ((-118, 48, 50), (128, 48, 52)):
        c.drawCircle(wx, wy, r, L(15)); c.drawCircle(wx, wy, 13, P)
        for a in range(0, 180, 30): c.drawLine(wx-r*math.cos(math.radians(a)), wy-r*math.sin(math.radians(a)), wx+r*math.cos(math.radians(a)), wy+r*math.sin(math.radians(a)), L(3))
    pth = skia.Path(); pth.addPoly([skia.Point(*p) for p in [(-150, -32), (-96, -44), (-40, -30), (-22, -62), (40, -70), (66, -46), (58, -20), (40, 10), (48, 52), (-30, 62), (-62, 40), (-70, 4), (-110, -10)]], True); c.drawPath(pth, P)
    c.drawLine(62, -78, 128, 48, L(12)); c.drawLine(50, -82, 118, 48, L(8)); c.drawLine(66, -84, 24, -104, L(9)); c.drawLine(66, -84, 92, -98, L(7)); c.drawCircle(84, -56, 17, P)
    c.drawLine(-118, 48, 10, 40, L(12)); c.drawLine(-140, 70, 20, 64, L(13)); c.drawLine(0, 62, 22, 92, L(6)); c.restore()
    sf.makeImageSnapshot().save(d+'/shirt.png', skia.kPNG)

def _sweep(pts, w, th, center, n=22, taper=(.55, .8), tip=True):
    """mecha: fita grossa seguindo a curva, normal apontando para fora da cabeca"""
    P = np.array(pts, float); t = np.linspace(0, len(P)-1, n); out = []
    for q in t:                                            # catmull-rom
        i = min(int(q), len(P)-2); f = q-i; p0, p1, p2, p3 = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, len(P)-1)]
        out.append(.5*((2*p1)+(-p0+p2)*f+(2*p0-5*p1+4*p2-p3)*f*f+(-p0+3*p1-3*p2+p3)*f**3))
    c = np.array(out); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = c-np.array(center); N -= (N*T).sum(1)[:, None]*T; N /= np.linalg.norm(N, axis=1)[:, None]; B = np.cross(T, N)
    prof = [(-1, -.5), (-.86, .28), (-.45, .62), (0, .42), (.45, .62), (.86, .28), (1, -.5), (0, -.75)]
    k = len(prof); s = np.linspace(0, 1, n); W = w/2*np.interp(s, [0, .25, .75, 1], [taper[0], 1, 1, taper[1]]); H = th*np.interp(s, [0, .2, .85, 1], [.5, 1, 1, .7])
    V = np.concatenate([c[i]+np.array([B[i]*a*W[i]+N[i]*b*H[i] for a, b in prof]) for i in range(n)])
    uv = [((a+1)/2, 1-s[i]) for i in range(n) for a, b in prof]
    F = [(i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j) for i in range(n-1) for j in range(k)]
    F += [tuple(range(k))[::-1], tuple(range((n-1)*k, n*k))]
    return V, F, uv

class Decorar:
    J = ['hips', 'waist', 'neck', 'shL', 'elL', 'haL', 'shR', 'elR', 'haR', 'hiL', 'knL', 'anL', 'hiR', 'knR', 'anR']
    def __init__(s, tex, face_seq, nframes, still=None):
        s.root = empty('D_root'); e = lambda n, l, p: empty('D_'+n, l, p)
        s.j = j = {}
        j['hips'] = e('hips', (0, 0, 2.27), s.root); j['waist'] = e('waist', (0, 0, .42), j['hips']); j['neck'] = e('neck', (0, 0, 1.70), j['waist'])
        for sd, k in ((1, 'L'), (-1, 'R')):
            j['sh'+k] = e('sh'+k, (sd*1.02, 0, 1.36), j['waist']); j['el'+k] = e('el'+k, (sd*.36, 0, -.92), j['sh'+k]); j['ha'+k] = e('ha'+k, (0, 0, -.72), j['el'+k])
            j['hi'+k] = e('hi'+k, (sd*.5, 0, 0), j['hips']); j['kn'+k] = e('kn'+k, (0, 0, -.98), j['hi'+k]); j['an'+k] = e('an'+k, (0, 0, -.90), j['kn'+k])
        skin = mat('skin', SKIN, .42, spec=.35); blk = mat('jacket', '#121214', .62, spec=.35, bump=.12, scale=3); blk2 = mat('jacket2', '#26272b', .6)
        jeans = imgmat('jeans', tex+'/jeans.png', .85, ext='REPEAT'); shirt = imgmat('shirt', tex+'/shirt.png', .7)
        white = mat('shoe', '#ececef', .45); sole = mat('sole', '#d4d4da', .6); sock = mat('sock', '#0b0b0d', .7); rip = mat('rip', '#30363a', .8); st = mat('stitch', '#3d6a4a', .8)
        def part(n, f, parent):
            a = Acc(); f(a); return a.obj('D_'+n, parent)
        # --- tronco
        part('lt', lambda a: (a.rbox((0, 0, .10), (1.96, .96, .66), blk2, .07)), j['hips'])
        def ut(a):
            a.rbox((0, 0, .80), (1.94, .94, 1.72), mat('shirtb', '#0f5ca0', .7), .10)
            for sd in (1, -1):
                a.rbox((sd*.67, 0, .78), (.70, 1.08, 1.80), blk, .09)                       # frente aberta da jaqueta
                a.rbox((sd*.36, -.52, 1.02), (.12, .07, 1.30), blk2, .025, (0, 0, sd*.12))  # lapela
                a.rbox((sd*.70, -.545, .30), (.44, .03, .05), blk2, .01)                    # bolso
            a.rbox((0, .30, .78), (1.3, .52, 1.80), blk, .09)
            a.rbox((0, .06, 1.70), (1.02, .86, .16), blk, .06)                              # gola
        part('ut', ut, j['waist'])
        def band(a):
            for sd in (1, -1): a.rbox((sd*.68, 0, .0), (.72, 1.12, .36), blk, .06); a.rbox((sd*.68, 0, .20), (.725, 1.13, .035), blk2, .01)
            a.rbox((0, .30, .0), (1.3, .54, .36), blk, .06); a.rbox((0, .31, .2), (1.3, .545, .035), blk2, .01)
        part('band', band, j['waist'])
        quadimg('D_moto', (0, -.485, .68), .62, 1.62, shirt, parent=j['waist'])
        part('coll', lambda a: (a.blob((0, -.40, 1.72), .33, skin, amp=0, sub=4, sq=(1, .30, .56)), a.cyl((0, -.05, 1.5), (0, -.02, 1.80), .32, skin, n=28)), j['waist'])
        # --- bracos
        for sd, k in ((1, 'L'), (-1, 'R')):
            def up(a):
                a.push(M=np.block([[rotm(ry=-sd*.0), np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]]))
                a.rbox((sd*.36, 0, -.30), (.80, .86, .98), blk, .12); a.rbox((sd*.36, 0, -.755), (.815, .875, .07), blk2, .025)
                a.rbox((sd*.36, 0, -.80), (.70, .74, .5), skin, .12); a.pop()
            part('ua'+k, up, j['sh'+k])
            part('fa'+k, lambda a: (a.cyl((-.34, 0, 0), (.34, 0, 0), .35, skin, n=20), a.rbox((0, 0, -.36), (.74, .76, .80), skin, .10)), j['el'+k])
            def hand(a):
                a.rbox((0, .02, -.16), (.62, .66, .42), skin, .13)
                a.rbox((0, .13, -.44), (.60, .36, .42), skin, .12); a.rbox((0, -.13, -.55), (.58, .34, .26), skin, .11, (.25, 0, 0))
                a.rbox((-sd*.20, -.30, -.26), (.22, .24, .42), skin, .09, (.25, 0, sd*.15))
            part('ha'+k, hand, j['ha'+k])
        # --- pernas (jeans com UV em caixa)
        for sd, k in ((1, 'L'), (-1, 'R')):
            for nm, jn, c, sz in (('th', 'hi', (0, 0, -.46), (.97, .98, 1.10)), ('sh', 'kn', (0, 0, -.40), (.95, .96, .86))):
                a = Acc(); a.rbox(c, sz, jeans, .07)
                if nm == 'th': a.cyl((-.46, 0, -.98), (.46, 0, -.98), .46, jeans, n=20)
                o = a.obj('D_'+nm+k, j[jn+k]); me = o.data; uv = me.uv_layers.new(name='UVMap')
                for p in me.polygons:
                    ax = max(range(3), key=lambda i: abs(p.normal[i]))
                    for li in p.loop_indices:
                        q = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = ((q.y, q.x, q.x)[ax]*.9+.5*sd, (q.z, q.z, q.y)[ax]*.9)
            def det(a):
                a.rbox((sd*.02, -.485, -.03), (.90, .03, .085), rip, .012, (0, sd*-.10, 0)); a.rbox((sd*.02, -.482, .05), (.92, .03, .06), sock, .012, (0, sd*-.13, 0))
                for q in range(9): a.box((-.40+q*.10, -.487, -.53), (.055, .012, .014), st, 0)
                a.rbox((0, 0, -.76), (.93, .94, .30), sock, .06)
            part('det'+k, det, j['kn'+k])
            def shoe(a):
                a.rbox((0, 0, .02), (.94, 1.0, .40), sock, .10)
                a.rbox((0, -.34, -.10), (.955, .80, .40), white, .19, seg=5); a.rbox((0, -.30, .06), (.66, .46, .16), white, .07, (.22, 0, 0))
                a.rbox((0, -.10, -.28), (.985, 1.30, .18), sole, .05)
                for q in range(11): a.box((-.40+q*.080, -.752, -.28), (.040, .02, .15), white, 0)
                for q in range(13):
                    for z in (-1, 1): a.box((z*.494, -.68+q*.10, -.28), (.02, .045, .15), white, 0)
            part('sho'+k, shoe, j['an'+k])
        # --- cabeca
        v, f = _boxT((1.34, 1.24, 1.36), 0); import bmesh
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in v]; [bm.faces.new([vs[i] for i in q]) for q in f]
        bmesh.ops.bevel(bm, geom=bm.edges[:]+bm.verts[:], offset=.34, segments=7, affect='EDGES', profile=.5)
        for q in bm.verts:                                  # queixo levemente mais largo, como na referencia
            q.co.x *= 1+.05*max(0, -q.co.z/.68)
            q.co.z += .74
        me = bpy.data.meshes.new('head'); bm.to_mesh(me); bm.free(); hd = bpy.data.objects.new('D_head', me); bpy.context.scene.collection.objects.link(hd); hd.parent = j['neck']
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        uv = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:
                q = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (.5+q.x/1.36, (q.z-.06)/1.36) if p.normal.y < -.02 else (.02, .98)
        s.facemat = imgmat('face', still or face_seq, .42, sequence=None if still else nframes, spec=.35)
        me.materials.append(s.facemat)
        part('neck', lambda a: a.cyl((0, 0, -.16), (0, 0, .2), .34, skin, n=20), j['neck'])
        s.hair(tex); s.sword()
    def hair(s, tex):
        m = imgmat('hair', tex+'/hair.png', .46, spec=.5); C = (0, .05, .75); V = []; F = []; U = []
        def st(p, w, th=.10, tp=(.6, .85)):
            v, f, u = _sweep(p, w, th, C, taper=tp); o = sum(map(len, V)); V.append(v); F.extend([tuple(i+o for i in q) for q in f]); U.extend(u)
        # camada interna (couro) + mechas de tras
        for a in np.linspace(math.radians(-8), math.radians(188), 11):
            x, y = math.cos(a), math.sin(a); r = .74; L = .22 if y > .3 else .36
            st([(x*.08, .10+y*.05, 1.50), (x*.50, .06+y*.46, 1.42), (x*r, .02+y*.70, 1.02), (x*(r+.05), .02+y*.76, .62), (x*(r+.03), .02+y*.74, L-.02)], .46, .11)
        for a in np.linspace(math.radians(8), math.radians(172), 8):
            x, y = math.cos(a), math.sin(a)
            st([(x*.05, .12, 1.60), (x*.52, .06+y*.50, 1.50), (x*.82, .03+y*.78, 1.08), (x*.88, .03+y*.84, .74), (x*.86, .03+y*.83, .50 if y > .4 else .42)], .36, .10)
        X = -1                                             # lado esquerdo do espectador = -X do personagem
        # topete central caindo na testa (a "tira de bacon" da frente)
        st([(.04, .28, 1.56), (.02, -.14, 1.66), (.10, -.52, 1.50), (.17, -.745, 1.22), (.19, -.76, .93)], .29, .10, (.8, .95))
        st([(-.10, .20, 1.58), (-.14, -.16, 1.62), (-.10, -.50, 1.52), (-.16, -.68, 1.36)], .26, .08, (.7, .5))
        # lado esquerdo do espectador: arco aberto que cai na lateral do rosto
        st([(-.02, .12, 1.62), (-.28, -.30, 1.66), (-.56, -.58, 1.42), (-.70, -.66, 1.04), (-.68, -.64, .76)], .30, .10)
        st([(-.05, .16, 1.60), (-.42, -.14, 1.62), (-.74, -.40, 1.36), (-.84, -.46, .96), (-.82, -.44, .54)], .34, .11)
        st([(-.05, .22, 1.58), (-.50, .06, 1.58), (-.84, -.12, 1.26), (-.94, -.14, .84), (-.92, -.12, .38)], .36, .11)
        st([(-.10, .30, 1.56), (-.50, .22, 1.60), (-.88, .12, 1.28), (-.98, .10, .82), (-1.0, .08, .44)], .32, .10)
        # lado direito do espectador: volume grande em camadas ate o maxilar
        st([(.06, .10, 1.62), (.36, -.32, 1.62), (.60, -.60, 1.36), (.72, -.66, 1.02), (.76, -.62, .72)], .30, .10)
        st([(.06, .14, 1.62), (.46, -.16, 1.64), (.78, -.42, 1.36), (.88, -.48, .96), (.90, -.46, .56)], .36, .11)
        st([(.06, .20, 1.60), (.54, .04, 1.62), (.90, -.14, 1.30), (.99, -.18, .86), (1.0, -.16, .40)], .38, .11)
        st([(.10, .28, 1.58), (.54, .24, 1.62), (.92, .14, 1.30), (1.02, .12, .84), (1.0, .10, .34)], .34, .10)
        # tufos do topo
        st([(-.20, .30, 1.52), (-.34, .10, 1.72), (-.46, -.06, 1.80), (-.62, -.16, 1.72)], .24, .09, (.8, .35))
        st([(.02, .40, 1.50), (.10, .10, 1.72), (.30, -.10, 1.74), (.52, -.24, 1.62)], .32, .09, (.8, .5))
        o = meshobj('D_hair', np.vstack(V), F, m, U, False, s.j['neck'])
        cap = Acc(); cap.blob((0, .10, .86), .70, mat('scalp', '#6b2b08', .6), amp=0, sq=(1.05, .92, .98)); c = cap.obj('D_scalp', s.j['neck'])
        o.location.z = c.location.z = -.03
        return o
    def sword(s):
        e = empty('D_sword', (-1.12, -.16, .24), s.j['hips']); e.rotation_euler = (.10, -.10, 0)
        cy = mat('gem', '#6fe0e4', .18, emit=.25, coat=.5); ce = mat('gemc', '#b8fbff', .1, emit=.9); hk = mat('grip', '#141416', .6); gr = mat('guard', '#8b8f96', .35, .6)
        mg = mat('blademg', '#c21ee0', .22, emit=.55); gn = mat('bladegn', '#3fdc36', .22, emit=.55); a = Acc()
        a.cyl((0, 0, .86), (0, 0, 1.0), .085, cy, .15, 8, False); a.cyl((0, 0, 1.0), (0, 0, 1.10), .15, cy, .13, 8, False); a.cyl((0, 0, 1.09), (0, 0, 1.115), .09, ce, n=8)
        for q in range(8): a.cyl((0, 0, .30+q*.07), (0, 0, .355+q*.07), .085, hk, .075, 10)
        a.cyl((0, 0, .22), (0, 0, .31), .17, gr, .12, 8, False); a.box((0, 0, .17), (.40, .16, .07), cy, .02)
        for sd in (1, -1): a.box((sd*.13, 0, .08), (.11, .17, .15), hk, .02); a.box((sd*.21, 0, .20), (.05, .12, .13), mg if sd < 0 else gn, .015)
        a.box((0, 0, -.05), (.10, .05, .34), mg, .02); a.box((.05, 0, -.30), (.16, .06, .60), mg, .02); a.box((-.05, 0, -.12), (.07, .055, .30), cy, .02)
        a.box((.055, 0, -.80), (.15, .06, .48), gn, .02); a.cyl((.055, 0, -1.03), (.055, 0, -1.18), .075, gn, .01, 4, False)
        a.obj('D_blade', e)
    # ---------- pose
    def pose(s, f, loc=(0, 0, 0), rz=0, P=None, dz=0, tilt=(0, 0)):
        """P: articulacao -> (frente, lado, giro) em graus. frente>0 = para a frente do personagem"""
        P = P or {}; key(s.root, f, loc, (0, 0, rz))
        for n in s.J:
            a = P.get(n, (0, 0, 0)); a = tuple(a)+(0,)*(3-len(a)); fr, sd, tw = [math.radians(q) for q in a]
            if n in ('waist', 'neck', 'hips'): r = (fr, sd, tw)          # inclina para a frente (-Y)
            elif n[:2] == 'kn': r = (fr, 0, 0)                            # joelho dobra para tras
            elif n[-1] == 'L': r = (-fr, -sd, tw)
            else: r = (-fr, sd, -tw)
            if n == 'hips': s.j[n].location.z = 2.27+dz; s.j[n].keyframe_insert('location', frame=f)
            key(s.j[n], f, rot=r)

def add(*Ps):
    o = {}
    for P in Ps:
        for k, v in P.items():
            v = tuple(v)+(0,)*(3-len(v)); w = o.get(k, (0, 0, 0)); o[k] = tuple(a+b for a, b in zip(v, w))
    return o
def blend(A, B, t):
    return {k: vlerp(tuple(A.get(k, (0, 0, 0)))+(0,)*(3-len(A.get(k, (0, 0, 0)))), tuple(B.get(k, (0, 0, 0)))+(0,)*(3-len(B.get(k, (0, 0, 0)))), t) for k in set(A) | set(B)}

IDLE = dict(shL=(4, 14), shR=(4, 14), elL=(12,), elR=(12,), hiL=(0, 3), hiR=(0, 3))
def idle(t, e=1):
    b = math.sin(t*2.2)*e
    return add(IDLE, dict(waist=(1+b*1.2, nz(t*.5, 3)*1.2), neck=(-b*.8, nz(t*.6, 5)*2.0, nz(t*.45, 7)*3), shL=(b*1.5, b*1.2), shR=(b*1.5, b*1.2)))
def gait(ph, run=0., amp=1.):
    """ph em ciclos (2 passos). devolve (pose, dz)"""
    a = 2*math.pi*ph; S, C = math.sin(a), math.cos(a); r = run
    hip = lerp(27, 54, r)*amp; kn = lerp(38, 92, r)*amp; arm = lerp(24, 62, r)*amp; el = lerp(16, 86, r)
    def leg(s, c):
        h = hip*s + lerp(3, 12, r); k = kn*max(0, math.sin(math.asin(max(-1, min(1, s)))) *0 + max(0, c))**1.2 + lerp(5, 14, r)
        return h, k
    hL, kL = leg(S, C); hR, kR = leg(-S, -C)
    P = dict(hiL=(hL, 2), knL=(kL,), anL=(kL*.25-hL*.35,), hiR=(hR, 2), knR=(kR,), anR=(kR*.25-hR*.35,),
             shL=(-arm*S+lerp(3, 6, r), lerp(9, 13, r)), shR=(arm*S+lerp(3, 6, r), lerp(9, 13, r)), elL=(el+arm*.3*max(0, -S),), elR=(el+arm*.3*max(0, S),),
             waist=(lerp(3, 16, r), 0, -S*lerp(7, 13, r)*amp), hips=(lerp(0, 5, r), C*lerp(1.5, 2.5, r)*0, S*lerp(5, 9, r)*amp), neck=(lerp(-2, -13, r), 0, S*lerp(3, 6, r)*amp))
    dz = lerp(-.03, -.12, r) + abs(C)*lerp(.05, .20, r)*amp - lerp(.02, .06, r)
    return P, dz
STRIDE_WALK, STRIDE_RUN = 3.6, 8.2                          # unidades por ciclo
