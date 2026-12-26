"""Todos os planos do curta. Tempos em segundos na linha do tempo global (ver vo_build.py)."""
import math, os, zlib
import numpy as np, bpy
from mathutils import Vector, Matrix
from rb import *
import rb, face as FC, decorar as DC, invertido as IV, sets as S, sets2 as S2
from decorar import gait, idle, add, blend, IDLE, STRIDE_WALK, STRIDE_RUN
PI = math.pi; SHOTS = {}
def shot(name, t0, t1, look, **k):
    def d(fn): SHOTS[name] = dict(name=name, f0=round(t0*24), f1=round(t1*24), look=look, fn=fn, **k); return fn
    return d

class Ctx:
    def __init__(s, sh, frames=None):
        s.sh = sh; s.N = sh['f1']-sh['f0']; s.frames = frames or list(range(1, s.N+1)); s.vis = np.load(W+'/vo/vis.npy'); s.cam = Cam(); s.dur = s.N/24
    def t(s, f): return (f-1)/24
    def T(s, f): return (s.sh['f0']+f-1)/24
    def all(s): return range(1, s.N+1)
    def dec(s, fn, lips=True):
        """fn(t)-> expressao (nome, ou dict). desenha a sequencia de rostos com piscadas e fala"""
        d = f"{W}/faces/{s.sh['name']}"; os.makedirs(d, exist_ok=True); rg = np.random.default_rng(zlib.crc32(s.sh['name'].encode()) % 999); bl = []; q = .5+rg.random()
        while q < s.dur: bl.append(q); q += rg.uniform(1.3, 2.8)
        for f in s.frames if len(s.frames) < s.N else s.all():
            t = s.t(f); p = fn(t); p = FC.exp(p) if isinstance(p, str) else dict(p); b = max([0]+[1-abs(t-x-.06)/.085 for x in bl]) if p['wide'] < .7 else 0
            if lips:
                g = min(s.sh['f0']+f-1, len(s.vis)-1); o, w = s.vis[g]; sp = max(s.vis[max(0, g-4):g+5, 0]); k = smooth(sp, .03, .25)
                p['sk'] *= 1-k; p['ch'] *= 1-k*.8; p['mw'] = lerp(p['mw'], (.17+.17*w)*(1+.25*p['wide']), k); p['mo'] = lerp(p['mo'], o*.185*(1+.25*p['wide']), k); p['mc'] = lerp(p['mc'], p['mc']*.6, k); p['wob'] *= 1-.6*k
            p['px'] += .10*nz(t*2.2, 11)*(1 if p['wide'] < .7 else .5); FC.draw(p, max(0, min(1, b)), f'{d}/f_{f:04d}.png')
        first = f'{d}/f_{s.frames[0]:04d}.png'
        if not os.path.exists(f'{d}/f_0001.png'): FC.draw(FC.exp('smirk'), 0, f'{d}/f_0001.png')
        s.d = DC.Decorar(W+'/tex', f'{d}/f_0001.png', s.N); return s.d

def E(*ks):
    """[(t,'expr'),...] interpolado"""
    ks = [(t, FC.exp(e) if isinstance(e, str) else e) for t, e in ks]
    def f(t):
        if t <= ks[0][0]: return ks[0][1]
        for (a, x), (b, y) in zip(ks, ks[1:]):
            if t <= b: return FC.mix(x, y, smooth(t, a, b))
        return ks[-1][1]
    return f
def hd(dx, dy): return math.atan2(dx, -dy)                      # angulo para o personagem olhar em (dx,dy)
def crouch(k, w=1): return dict(hiL=(72*k, 4), hiR=(58*k, 4), knL=(105*k,), knR=(98*k,), anL=(28*k,), anR=(34*k,), waist=(26*k*w,), hips=(8*k*w,), neck=(-22*k*w,))
def cz(k): return -.92*k*(.55+.45*k)
SCARED = dict(shL=(38, 16), shR=(44, 14), elL=(78,), elR=(70,), waist=(-7, 0), neck=(-4, 0), hiL=(-8, 6), hiR=(9, 5), knL=(8,), knR=(10,))

# ---------- luz ----------
def day():
    world('#1f7fd8', '#86ccf2', '#d8eef6', .95, clouds=.95); light('SUN', 'sun', (0, 0, 50), 4.3, '#fff0d2', .018, rot=(math.radians(50), 0, math.radians(-34)))
def deadlight(key=1.0, rim=150, amb=.62):
    world('#33413d', '#93a59b', '#59665f', amb, clouds=.55, ccol='#1f2926'); light('SUN', 'moon', (0, 0, 50), 1.5*key, '#cfe6da', .05, rot=(math.radians(60), 0, math.radians(rim)))
def follow(name, e, col, size, off):
    """luz de cinema que acompanha o personagem"""
    l = light('AREA', name, (0, 0, 0), e, col, size); l['off'] = off; return l
def put(l, f, p, tgt=None):
    o = Vector(l['off']); l.location = Vector(p)+o; l.rotation_euler = (Vector(tgt or (p[0], p[1], p[2]+3.6))-l.location).to_track_quat('-Z', 'Y').to_euler(); l.keyframe_insert('location', frame=f); l.keyframe_insert('rotation_euler', frame=f)
def flick(t, seed=0, base=1., deep=.85):
    """lampada falhando"""
    r = np.random.default_rng(int(t*24)*31+seed); s = math.sin(t*7.3+seed)*math.sin(t*3.1+seed*2)
    return base*(1-deep*(r.random() < (.55 if s > .35 else .04)))
def emkey(m, f, v):
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']; b.default_value = v; b.keyframe_insert('default_value', frame=f)

# =============== CENA 1: a cidade e a barreira ===============
@shot('s01', 0, 3.1, 'day')
def _(C):
    S.city(False); day(); k = light('AREA', 'k', (-3, -13, 7), 420, '#fff4e2', 5, target=(1.5, 0, 4)); d = C.dec(E((0, 'smirk'), (.9, 'serious'), (3, 'worry')))
    for f in C.all():
        t = C.t(f); ph = t*1.05; P, dz = gait(ph, 0, .8*(1-smooth(t, 1.6, 2.2))); m = smooth(t, 1.6, 2.2); P = blend(P, add(idle(t), dict(shR=(30*m, 6), elR=(62*m,))), m); y = 3.4-STRIDE_WALK*.8*min(t, 2.0)*1.05*.9
        d.pose(f, (1.3, y, 0), 0, add(P, dict(neck=(-2, 0, 4*math.sin(t*2)))), dz*(1-m)); e = ease_out(t/1.15)
        C.cam.set(f, (lerp(6.5, .55, e)-t*.12, lerp(-26, -9.6, e), lerp(1.1, 4.1, e)), (1.3, lerp(40, y, e), lerp(26, 5.1, e)), lerp(20, 33, e), shake=.05, t=t)

@shot('s02', 3.1, 4.6, 'day')
def _(C):
    S.city(False); day(); light('AREA', 'k', (5.5, -8, 6.5), 420, '#fff4e2', 4, target=(1.3, -2, 4.8)); d = C.dec(E((0, 'worry')), True)
    for f in C.all():
        t = C.t(f); u = smooth(t, .55, 1.3); d.pose(f, (1.3, -2, 0), .35, add(idle(t), dict(neck=(-4-8*u, 0, -44*u), waist=(0, 0, -14*u))))
        C.cam.set(f, (3.5-t*.35, -7.5, 4.7), (1.05, -1.9, 5.1), 40, shake=.04, t=t)

def aerial(C, dead):
    """mesmo movimento de camera nas duas cidades: rima visual"""
    S.city(dead); (deadlight(2.2, 150, 1.0) if dead else day()); d = C.dec(lambda t: 'worry', False)
    for f in C.all():
        t = C.t(f); u = smooth(t/C.dur, -.15, 1.05); d.pose(f, (0, 0, 0), PI, add(idle(t), dict(neck=(-10,))))
        C.cam.set(f, (lerp(1.5, 7, u), lerp(-9, -72, u), lerp(6, 74, u)), (0, lerp(16, 74, u), lerp(9, 16, u)), lerp(27, 23, u), roll=lerp(.05, -.03, u), shake=.05, t=t)
@shot('s03', 4.6, 8.1, 'day')
def _(C): aerial(C, False)

@shot('s04', 8.1, 10.9, 'day')
def _(C):
    day(); a = Acc(); P = S.Pal(False); a.box((0, 0, -.5), (300, 200, 1), P('grass'), 0); a.box((0, -30, -.02), (9, 70, .1), P('walk'), 0); rg = np.random.default_rng(1)
    for i in range(16): x = rg.uniform(6, 34)*(1 if i % 2 else -1); a.blob((x, rg.uniform(-4, 6), 1.0), rg.uniform(1.1, 2), P('leaf' if i % 3 else 'leaf2'), i, .1)
    for s in (-1, 1):
        for y in np.arange(-26, 8, 1.1): a.box((s*5, y, 1.1), (.14, .5, 2.1), P('fence'), .0)
        a.box((s*5.05, -9, .8), (.1, 35, .16), P('fence'), 0); a.box((s*5.05, -9, 1.6), (.1, 35, .16), P('fence'), 0)
    a.obj('g'); S.barrier_seg(12, 170, 110, (.01, .02)); b = Acc(); r = mat('beacon', '#ff2a18', .4, emit=9); hz = mat('hazard0', '#d9a21c', .6)
    for x in np.arange(-60, 61, 15): b.box((x, 9.4, 26), (1.4, .7, 1.4), r, .2); b.box((x, 9.4, 58), (1.4, .7, 1.4), r, .2)
    b.box((0, 9.75, 1.0), (170, .4, 1.4), hz, 0); b.obj('b')
    im = S.sign_png(W+'/tex/perigo.png', [('PERIGO', 200), ('NÃO ULTRAPASSE', 98), ('ZONA PROIBIDA', 98)], 900, 620, (222, 178, 34), (22, 18, 14), stripes=True, border=False, grunge=.5); quadimg('sg', (1.5, 9.45, 11.2), 10.4, 7.2, imgmat('sg', im, .5))
    light('AREA', 'k', (-5, -4, 7), 300, '#fff4e2', 4, target=(0, 3, 4)); d = C.dec(E((0, 'curious'), (1.2, 'worry')), True)
    for f in C.all():
        t = C.t(f); u = smooth(t, .05, 1.0); v = smooth(t, .6, 2.3); tr = smooth(t, .55, 1.15)
        d.pose(f, (-.5, 3.2, 0), lerp(PI, PI+2.62, tr), add(idle(t), dict(neck=(-30*(1-tr), 0, 18*tr))))
        C.cam.set(f, (lerp(1.6, 2.3, u), lerp(-9, -4.6, v), lerp(.8, 3.6, v)), (lerp(.6, .0, v), lerp(6, 3.2, v), lerp(lerp(22, 14, u), 5.5, v)), lerp(20, 31, v), shake=.05, t=t)

# =============== CENA 2: o beco e a passagem ===============
def alleyset(C, lp=1.):
    sh = S2.alley(); world('#1a2a52', '#36528a', '#1c2a48', .85); light('SUN', 'moon', (0, 0, 50), 1.1, '#8fb4ff', .05, rot=(math.radians(30), 0, math.radians(20)))
    light('SPOT', 'lp', (3.1, 1, 7.6), 2600*lp, '#ffb765', .3, target=(-.6, 2.6, 0), spot=2.1, blend=.8); lightcone('lp', (3.05, 1, 7.7), 7.6, .35, 3.6, '#ffb765', .16)
    light('POINT', 'win', (-3.2, -9, 9.5), 160, '#ffcf86', .8); light('AREA', 'back', (0, -26, 14), 2600, '#86a8ff', 6, target=(0, 0, 3)); return sh
@shot('s05', 10.9, 13.6, 'night')
def _(C):
    sh = alleyset(C); fl = follow('fl', 260, '#a8c4ff', 3, (-2.6, -5, 7)); light('AREA', 'end', (0, 6, 15), 900, '#8fb0ff', 5, target=(0, 13, 6)); d = C.dec(lambda t: 'curious', False)
    for f in C.all():
        t = C.t(f); y = -15+STRIDE_WALK*1.0*t*1.05; P, dz = gait(t*1.05, 0, .95); d.pose(f, (.25, y, 0), PI, add(P, dict(neck=(-3, 0, 30*math.sin(t*2.1)))), dz); put(fl, f, (.25, y, 0))
        C.cam.set(f, (lerp(-2.0, -1.2, t/2.7), y-8.6+t*.25, lerp(1.0, 2.5, t/2.7)), (.1, y+6, lerp(5.2, 4.1, t/2.7)), 27, roll=.02, shake=.09, t=t)
@shot('s06', 13.6, 15.75, 'night')
def _(C):
    sh = alleyset(C, .30); fl = follow('fl', 190, '#e6ecff', 2.5, (2.6, 3.4, 6.2)); d = C.dec(E((0, 'curious'), (.8, 'curious'), (1.5, dict(FC.exp('curious'), eo=.13, by=-.05, wide=.5, py=.4))), True)
    for f in C.all():
        t = C.t(f); u = 1-smooth(t, .85, 1.35); y = 1.2+2.1*(min(t, 1.1)+.0); P, dz = gait(t*1.0, 0, .75*u); P = blend(idle(t), P, u); lean = smooth(t, 1.0, 1.7)
        d.pose(f, (0, y, 0), PI, add(P, dict(waist=(12*lean,), neck=(2*lean, 0, -10*lean))), dz*u); put(fl, f, (0, y, 0)); C.cam.set(f, (lerp(-1.1, -.7, t/2.1), y+5.4-lean*.7, 4.3), (.05, y, 4.85), 36, shake=.05, t=t)
@shot('s07', 15.75, 18.1, 'night')
def _(C):
    sh = alleyset(C); g = light('AREA', 'gl', (0, 17.5, 2.6), 0, '#c4ffe6', 2.6, rot=(-PI/2, 0, 0), sy=4); bk = mat('glowend', '#d8fff0', .5, emit=0, ecol='#c8ffe8'); q = Acc(); q.box((0, 27.8, 2.4), (3.4, .1, 4.6), bk, 0); q.obj('ge'); fl = follow('fl', 260, '#9fc0ff', 3, (2.4, -5.6, 6.5)); d = C.dec(E((0, 'curious'), (1.6, 'shock')), False)
    for f in C.all():
        t = C.t(f); u = smooth(t, .35, 1.45); k = smooth(t, .0, .35)*(1-smooth(t, 1.55, 1.9)); d.pose(f, (lerp(-.7, -2.75, u), 9.0, 0), PI-.10*u-.35*smooth(t, 1.5, 1.9), add(IDLE, dict(shL=(82*k, -4-6*u), elL=(14,), shR=(78*k, 8-18*u), elR=(18,), waist=(10*k, 0, -16+34*u), neck=(-2, 0, -10+18*u), hiL=(16*k, 6), hiR=(-14*k, 6), knR=(10,))), -.05)
        key(sh, f, (lerp(0, -3.3, u), 11.2+.0*u, 0), (-.10, 0, .05*u)); keyval(g.data, 'energy', f, 900*smooth(t, .5, 1.5)); emkey(bk, f, 5*smooth(t, .3, 1.2)); put(fl, f, (-.6, 9, 0))
        C.cam.set(f, (lerp(-2.2, 1.7, smooth(t/2.2)), lerp(-.4, 1.4, t/2.35), lerp(3.2, 3.6, t/2.35)), (lerp(-.4, -.75, t/2.35), 11.5, lerp(3.5, 3.2, t/2.35)), 28, shake=.07+.12*(.35 < t < 1.4), t=t)
@shot('s08', 18.1, 20.2, 'tun')
def _(C):
    sh = alleyset(C); key(sh, 1, (-3.3, 11.2, 0), (-.1, 0, .05)); d = C.dec(E((0, 'curious'), (1.2, 'worry')), True); light('AREA', 'fr', (0, 29.5, 3.2), 900, '#c4ffe6', 3, target=(0, 18, 2.6)); light('AREA', 'wm', (0, 9, 4), 260, '#ffb060', 3, target=(0, 18, 2.4))
    for f in C.all():
        t = C.t(f); y = 13.2+3.0*t; P, dz = gait(t*.95, 0, .7); ck = .22; P = add(P, crouch(ck, 1.2)); P['shR'] = (62, 30); P['elR'] = (40,); d.pose(f, (0, y, 0), PI, add(P, dict(neck=(-6, 0, 10*math.sin(t*3)))), dz+cz(ck)); C.cam.set(f, (.45, lerp(27.2, 25.9, t/2.1), 2.9), (0, y, 3.55), 27, roll=-.03, shake=.07, t=t)

# =============== CENA 3: a segunda cidade ===============
def flickerlamps(C, lamps, near, n=3, e=2600):
    L = sorted(lamps, key=lambda o: (o.location-Vector(near)).length)[:n]; out = []
    for i, o in enumerate(L):
        s = 1 if abs(o.rotation_euler.z) < 1 else -1; p = (o.location.x-2.7*s, o.location.y, 9.75); l = light('SPOT', 'fl%d' % i, p, e, '#ffe2a8', .3, rot=(0, 0, 0), spot=2.0, blend=.8); c = lightcone('fl%d' % i, p, 9.7, .3, 5, '#ffe2a8', .10); b = Acc(); m = mat('fb%d' % i, '#fff2cc', .4, emit=16); b.box(p, (.7, .55, .1), m, .02); b.obj('fbo%d' % i)
        cs = rb._M['cone_fl%d' % i].node_tree.nodes['STR'].inputs[1]
        for f in C.all(): v = flick(C.T(f), i*5); keyval(l.data, 'energy', f, e*v); emkey(m, f, 16*v); cs.default_value = .10*v; cs.keyframe_insert('default_value', frame=f)
        out.append(l)
    return out
@shot('s09', 20.2, 23.35, 'dead')
def _(C):
    P, L, inst = S.city(True); deadlight(1.5, 160, 1.0); S.barrier_seg(-40, 70, 60, (3.6, 5.7), True, 1); S2.tunnel(-54, 12); d = C.dec(E((0, 'worry'), (2, 'shock')), False)
    im = S.sign_png(W+'/tex/placa.png', [('VOCÊ NÃO', 150), ('DEVERIA TER', 150), ('CHEGADO', 150), ('ATÉ AQUI.', 150)], 1000, 820, (188, 180, 158), (150, 16, 12), grunge=.9); quadimg('placa', (3.9, -19, 6.6), 7.0, 5.74, imgmat('placa', im, .6), PI/2, -.12); a = Acc(); st = mat('d_black2', '#24292a', .6, .4, grime=.6)
    a.push((3.9, -19, 0), rz=-.12); [a.box((x, .25, 4.4), (.35, .35, 9.4), st, .04, (0, .03*x, 0)) for x in (-2.8, 2.8)]; a.box((0, .15, 6.6), (6.9, .2, 5.7), st, .05); a.pop(); a.obj('sp'); light('SPOT', 'ps', (1, -36, 9), 5200, '#e9fff4', .5, target=(3.9, -19, 6.6), spot=.7, blend=.6); fl = follow('fl', 230, '#d4efe4', 3, (-3, -4, 6)); flickerlamps(C, L, (0, -18, 0), 2)
    light('AREA', 'tl', (0, -49, 5.2), 60, '#cfeee0', 2, target=(0, -42, 2))
    for f in C.all():
        t = C.t(f); u = smooth(t, 1.75, 2.25); y = -35.8+STRIDE_WALK*1.15*min(t, 2.1); P_, dz = gait(t*1.15, 0, .9*(1-u)); x = lerp(0, -1.7, smooth(t, .2, 1.8)); d.pose(f, (x, y, 0), PI, add(blend(P_, idle(t), u), dict(neck=(-12*u, 0, 24*math.sin(t*2.2)*(1-u)-14*u))), dz*(1-u)); put(fl, f, (x, y, 0)); e = smooth(t, .1, 2.7)
        C.cam.set(f, (lerp(.15, .5, e), lerp(-44.6, -34.6, e), keys(e, [(0, 3.0), (.55, 3.7), (1, 4.9)])), (lerp(.2, 1.55, e), -12, lerp(4.4, 6.1, e)), lerp(24, 22, e), shake=.07, t=t)
@shot('s10', 23.35, 25.6, 'deadair')
def _(C): aerial(C, True)
@shot('s11', 25.6, 28.1, 'dead')
def _(C):
    P, L, inst = S.city(True); deadlight(1.2, 175, .8); d = C.dec(E((0, 'worry'), (1.2, 'curious'), (2.3, 'worry')), True); fl = follow('fl', 190, '#d8f0e6', 3, (-3.4, -4.4, 6)); rm = follow('rm', 260, '#ffe2a8', 2, (3.4, 5, 8)); flickerlamps(C, L, (0, 14, 0), 3)
    for f in C.all():
        t = C.t(f); y = 10-3.5*t; P_, dz = gait(t*.98, 0, .85); d.pose(f, (.6, y, 0), 0, add(P_, dict(neck=(-4, 0, 44*math.sin(t*2.0+.5)), shL=(10, 2), elL=(26,))), dz); put(fl, f, (.6, y, 0)); put(rm, f, (.6, y, 0)); C.cam.set(f, (-1.6+t*.5, y-8.8+t*.45, 2.5), (.75, y, 4.2), 29, roll=-.02, shake=.10, t=t)
def silhouette(C, there):
    """Decorar de costas; no telhado, uma silhueta parada. depois: nada."""
    P, L, inst = S.city(True, extras=True); deadlight(.8, 172, .9); d = C.dec(lambda t: 'worry', False); x, y0, h = -14.5, 58, 10.6; tw = S.tower(P, 1, 11, 11, 23, 5).obj('ftw'); tw.location = (-3.5, 62, 0); H = 23.9
    fl = follow('fl', 150, '#d8f0e6', 3, (-3.4, -3, 6.4)); flickerlamps(C, L, (0, 24, 0), 2)
    if there:
        inv = IV.Invertido(W+'/inv.npz'); light('AREA', 'ib', (-3.5, 74, 34), 2600, '#dff5ea', 8, target=(-3.5, 58, 28))
        for f in C.all():
            t = C.t(f); inv.pose(f, IV.frame((-3.2, 57.6, H+5.75), (0, -1, 0), (.05, -.04, 1)), spine=(6, 0, 0), head=(8, 0, 38+4*nz(t*3, 2)), neck=(6, 0, 0), jaw=0, limbs={'lL': (-2.6, 57.6, H+.4), 'lR': (-3.9, 57.7, H+.4), 'lLd': (0, -1, -.2), 'lRd': (0, -1, -.2)}, poles={'lL': (0, -1, 0), 'lR': (0, -1, 0)}, curl=.2)
    for f in C.all():
        t = C.t(f); d.pose(f, (2.6, 21, 0), PI+(.15 if there else -.1), add(idle(t), dict(neck=(-14, 0, (52-90*smooth(t, .85, 1.25)) if there else -28)))); put(fl, f, (2.6, 21, 0)); u = smooth(t/C.dur); zz = smooth(t, .38, .80)*.9+.1*u
        C.cam.set(f, (.2, lerp(11.4, 13.6, u), 4.6), (lerp(.4, -1.9, zz), 58, lerp(13, 27.2, zz)) if there else (-1.9, 58, 27.2), lerp(25, 86, zz) if there else 86, shake=.10, t=t)
@shot('s12', 28.1, 29.55, 'deadtele')
def _(C): silhouette(C, True)
@shot('s13', 29.55, 30.35, 'dead')
def _(C):
    P, L, inst = S.city(True, far=False); deadlight(1.2, 175, .8); d = C.dec(E((0, 'worry'), (.35, 'fear')), False); fl = follow('fl', 170, '#d8f0e6', 2.5, (-2.6, -4, 6)); rm = follow('rm', 260, '#ffe2a8', 2, (3.4, 5, 8))
    for f in C.all(): t = C.t(f); d.pose(f, (0, 21, 0), 0, add(idle(t, 2), dict(neck=(-10, 0, -30+30*smooth(t, 0, .22))))); put(fl, f, (0, 21, 0)); put(rm, f, (0, 21, 0)); C.cam.set(f, (-.5, 15.9+t*1.0, 4.5), (0, 21, 4.95), 42, shake=.08, t=t)
@shot('s14', 30.35, 31.2, 'deadtele')
def _(C): silhouette(C, False)

# =============== CENA 4: a galeria, as marcas, o teto ===============
def gal(C, amb=.32, e=1.0, black=(2,)):
    tb = S2.gallery(); world('#3c4a43', '#55645c', '#2a332e', amb)
    for i, (m, l) in enumerate(tb):
        for f in C.all(): v = 0 if i in black else flick(C.T(f), i*7, 1, .9 if i in (1, 3) else .3); emkey(m, f, 9*v); keyval(l.data, 'energy', f, 190*e*v)
    return tb
CP = lambda x0, y0, th, H=11.: (lambda s: ((x0+math.sin(th)*s, y0-math.cos(th)*s, H), (math.sin(th), -math.cos(th), 0), (0, 0, -1)))   # caminho no teto
ROLL = 150
INVP = CP(-1.2, 26.6, -.12)
def hang(inv, f, t, twist=0, look=0, jaw=4, sway=.0):
    """parado no teto, corpo colado, cabeca pendurada"""
    return IV.crawl(inv, f, sway, INVP, head=(-28+look, 0, 0, twist), neck=(-12, 0, 0), jaw=jaw, height=1.5, wide=1.15)
@shot('s15', 31.2, 34.35, 'gal')
def _(C):
    gal(C); d = C.dec(E((0, 'curious'), (1.8, 'worry')), True); fl = follow('fl', 120, '#e2f6ea', 3, (4, -3.5, 6.5))
    for f in C.all():
        t = C.t(f); u = smooth(t, 1.35, 1.85); y = 1.6+3.7*min(t, 1.7)*1.05; P_, dz = gait(t*1.05, 0, .85*(1-u)); r = smooth(t, 1.8, 2.5)
        d.pose(f, (lerp(-3.6, -6.0, smooth(t, .2, 1.7)), y, 0), lerp(PI, hd(-1, .55), smooth(t, 1.1, 1.8)), add(blend(P_, idle(t), u), dict(shR=(88*r, 6), elR=(10*r,), waist=(6*r,), neck=(-14*r, 0, 12*math.sin(t*1.6)*(1-r)))), dz*(1-u)); put(fl, f, (-5, y, 0)); e = smooth(t, .4, 3)
        C.cam.set(f, (lerp(2.4, 1.6, e), lerp(-1.6, 5.0, e), lerp(3.2, 3.6, e)), (lerp(-4, -8, e), lerp(9, 11.4, e), lerp(4.6, 5.1, e)), 23, shake=.07, t=t)
@shot('s16', 34.35, 38.0, 'gal')
def _(C):
    gal(C, .30, 1.0); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: 'worry', False); light('AREA', 'ir', (3.5, 33, 8.6), 420, '#e8fff2', 3, target=(-1.5, 25, 10)); light('AREA', 'ik', (2.6, 15, 4), 110, '#dcf5e6', 3, target=(-1.5, 24, 10.4))
    for f in C.all():
        t = C.t(f); hang(inv, f, t, 0, 0, 4); d.pose(f, (-6.0, 8.1, 0), hd(-1, .55), add(idle(t), dict(shR=(88-60*smooth(t, .5, 1.2), 6), elR=(10,), neck=(-14-16*smooth(t, .3, 1.3), 0, 22*smooth(t, .5, 1.6)))))
        C.cam.set(f, keys(t, [(0, (-1.8, 9.2, 3.6)), (1.2, (-1.4, 9.2, 3.0)), (3.65, (-.2, 13.6, 3.6))]), keys(t, [(0, (-9, 12.6, 4.0)), (.95, (-8.6, 13.0, 9.4)), (1.75, (-5.0, 16, 11.4)), (2.55, (-1.6, 23.2, 9.8)), (3.65, (-1.5, 24.2, 9.6))]), keys(t, [(0, 27), (1.7, 23), (3.65, 34)]), roll=keys(t, [(0, 0.), (1.2, .10), (2.6, 0.)]), shake=.05, t=t)
@shot('s17', 38.0, 39.6, 'gal')
def _(C):
    gal(C, .26, .8); inv = IV.Invertido(W+'/inv.npz'); light('AREA', 'ir', (3.0, 30, 8), 380, '#e8fff2', 2, target=(-1.2, 23, 9)); light('AREA', 'ik', (-4, 17, 5), 120, '#dcf5e6', 2, target=(-1.2, 23, 9))
    for f in C.all():
        t = C.t(f); j = math.floor(t*9)/9; tw = ROLL*smooth(j, .25, 1.40)+4*nz(t*9, 3)*(t > .3); W_ = hang(inv, f, t, tw, 0, 4+22*smooth(t, .8, 1.4)); h = inv.headpos()
        C.cam.set(f, (h.x+.9, h.y-5.0+t*.95, h.z-1.1), (h.x, h.y, h.z-.05), 44, shake=.03, t=t)
@shot('s18', 39.6, 41.45, 'gal')
def _(C):
    gal(C, .34, 1.1); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(E((0, 'worry'), (.55, 'worry'), (.85, 'fear'), (1.6, 'shock')), False); fl = follow('fl', 160, '#e2f6ea', 2.5, (2.5, 5, 7.6)); g = Acc(); g.blob((0, 0, 0), .07, S.GOO(), amp=0, sub=2, sq=(1, 1, 2.2)); dp = g.obj('gota')
    for f in C.all():
        t = C.t(f); hang(inv, f, t, ROLL+5*nz(t*6, 3), 0, 26); u = smooth(t, .45, .8); b = smooth(t, .85, 1.8); P_ = blend(idle(t), add(SCARED, dict(neck=(-40, 0, 0))), u); d.pose(f, (-1.6, lerp(17.2, 15.6, b), 0), PI, add(P_, dict(neck=(-16*(1-u)+4*nz(t*8, 1)*u, 0, 0))), 0); put(fl, f, (-1.6, 17, 0)); key(dp, f, (-1.2, 18.2, max(.05, 9.2-16*max(0, t-.1)**2*1.4)))
        C.cam.set(f, (lerp(-.4, -.7, t/1.8), lerp(24.6, 23.6, t/1.8), 9.0-.5*t), (-1.5, 16.6, 3.6), 30, roll=.06, shake=.05, t=t)

# =============== CENA 5: a perseguicao ===============
@shot('s19', 41.45, 43.65, 'gal')
def _(C):
    gal(C, .34, 1.1); d = C.dec(E((0, 'fear'), (1.7, 'fear'), (2.1, 'scream')), True); fl = follow('fl', 150, '#e6faf0', 2.2, (-2.2, 4.4, 6.0)); rm = follow('rm', 200, '#bfe8d8', 2, (3, -4, 8))
    for f in C.all():
        t = C.t(f); P_, dz = gait(-t*.8, 0, .55); y = 15.6-1.9*t; d.pose(f, (-1.6, y, 0), PI, add(blend(P_, SCARED, .72), dict(neck=(-22+3*nz(t*11, 1), 0, 3*nz(t*13, 2)), waist=(2*nz(t*9, 4), 0, 0)))); put(fl, f, (-1.6, y, 0)); put(rm, f, (-1.6, y, 0)); C.cam.set(f, (-1.2, y+4.9-t*.75, 4.0+.2*t), (-1.6, y, 4.75), 38, roll=.05*t/2, shake=.06+.05*t, t=t)
@shot('s20', 43.65, 44.6, 'gal', mb=True)
def _(C):
    gal(C, .30, 1.0); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: 'scream', False); light('AREA', 'ir', (3.5, 33, 8), 420, '#e8fff2', 3, target=(-1.5, 22, 10)); light('AREA', 'ik', (2.6, 5, 5), 260, '#dcf5e6', 3, target=(-1.5, 16, 8)); Q = CP(-1.2, 26.6, -.03)
    for f in C.all():
        t = C.t(f); IV.crawl(inv, f, 15*max(0, t-.12), Q, head=(-26, 0, 8*nz(t*14, 2)), jaw=34, stride=6, lift=1.5); u = smooth(t, .05, .3); P_, dz = gait(t*2.2, 1, 1); y = 12-13*max(0, t-.15); d.pose(f, (-1.4, y, 0), lerp(PI, 0, u), blend(SCARED, P_, u), dz*u); C.cam.set(f, (.4, -1.0+0*t, 2.2), (-1.2, 14, lerp(6.8, 6.4, t)), 26, roll=-.05, shake=.35, t=t*1.6)
@shot('s21', 44.6, 45.4, 'gal', mb=True)
def _(C):
    gal(C, .28, .9); inv = IV.Invertido(W+'/inv.npz'); light('AREA', 'ir', (2.5, 24, 8), 520, '#e8fff2', 3, target=(-1, 14, 10)); light('AREA', 'ik', (1.6, 2, 6.5), 230, '#dcf5e6', 2, target=(-1.2, 10, 9)); Q = CP(-.6, 24, 0)
    for f in C.all(): t = C.t(f); IV.crawl(inv, f, 4+16.5*t, Q, head=(-20, 0, 16*nz(t*15, 2)), jaw=38, stride=6, lift=1.6); C.cam.set(f, (-.2, .6, 8.0), (-.6, 12, 9.0), 22, roll=.12*math.sin(t*9), shake=.4, t=t*2)

def downtown(L=118):
    """rua comercial da cidade morta: paredoes dos dois lados para o monstro escalar"""
    P = S.Pal(True); a = Acc(); rg = np.random.default_rng(21); a.box((0, 40, -.55), (120, 260, 1), P('conc'), 0); a.box((0, 40, -.02), (15, 220, .08), P('road'), 0)
    for y in np.arange(-60, 150, 7): a.box((0, y, .035), (.45, 3.4, .02), P('line'), 0)
    for s in (-1, 1):
        a.box((s*7.7, 40, .12), (.5, 220, .36), P('curb'), .05); [a.box((s*10.2, y, .08), (4.6, 4.1, .34), P('walk'), .04, (rg.uniform(-.02, .02), rg.uniform(-.03, .03), 0)) for y in np.arange(-60, 150, 4.2)]; y = -50; i = 0
        while y < 135:
            w = rg.uniform(13, 19); h = rg.uniform(24, 38); c = P(('tan', 'brick', 'tow1', 'tow3', 'blue', 'pink')[(i+(s > 0)*2) % 6]); a.box((s*18.5, y+w/2, h/2), (12, w-.15, h), c, 0); a.box((s*12.4, y+w/2, h), (.9, w, .8), P('trim'), .05); a.box((s*12.4, y+w/2, 6.6), (.7, w, .6), P('trim'), .05)
            n = int(w//3.4)
            for q in range(n):
                yy = y+w/2+(q-(n-1)/2)*3.3
                for z in np.arange(9.2, h-2, 4.3): S.window(a, P, (s*12.47, yy, z), 1.8, 2.5, 3 if s > 0 else 1, rg, True)
            a.box((s*12.45, y+w/2, 3.2), (.2, w-3, 4.2), P('glass'), 0); [a.box((s*12.35, y+1.5+q*(w-3)/4, 3.2), (.25, .25, 4.6), P('black'), 0) for q in range(5)]
            if rg.random() < .75: a.box((s*11.4, y+w/2, 6.0), (2.6, w-2.5, .2), P(('c1', 'mail', 'grass')[i % 3]), .02, (0, s*.38, 0)); a.box((s*12.1, y+w/2, 7.9), (.3, w-5, 1.5), P(('yel', 'c2', 'red')[i % 3]), .05, (rg.uniform(-.06, .06), 0, 0))
            y += w; i += 1
    D = [P('conc'), P('wood'), P('trim')]
    for _ in range(420): x, y = rg.uniform(-12, 12), rg.uniform(-40, 116); q = rg.uniform(.1, .5); a.box((x, y, q*.25), (q*rg.uniform(.6, 2.2), q, q*.5), D[rg.integers(3)], .02, (rg.uniform(-.4, .4), rg.uniform(-.4, .4), rg.uniform(0, 3)))
    a.obj('dt'); lamps = []; LP = S.lamp(P).obj('lampd'); LP.hide_render = True
    for i, y in enumerate(np.arange(-20, 112, 19)):
        s = 1 if i % 2 else -1; n = bpy.data.objects.new('l%d' % i, LP.data); bpy.context.scene.collection.objects.link(n); n.location = (s*8.4, y, 0); n.rotation_euler = (0, .04*s, 0 if s > 0 else PI); lamps.append(n)
    for i, (x, y, r, c) in enumerate([(5.2, 6, .3, 'c1'), (-5.4, 24, 2.8, 'c2'), (5.0, 41, -.5, 'c4'), (5.4, 60, .2, 'c3'), (5.5, 78, 2.7, 'c1')]): o = S.car(P, c, c == 'c3').obj('cd%d' % i); o.location = (x, y, -.15); o.rotation_euler = (.03, -.05, r)
    S2.bunker(112); return P, lamps
WALL = lambda s, z: (lambda q: ((s*12.0, q, z+1.2*math.sin(q*.11)), (0, 1, 0), (-s, 0, 0)))
RUNV = 15.5
@shot('s22', 45.4, 47.4, 'chase', mb=True)
def _(C):
    P, L = downtown(); deadlight(1.5, 20, .85); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: dict(FC.exp('scream'), mo=.18+.07*math.sin(t*22)), False); fl = follow('fl', 190, '#dff5ea', 3, (-3, 6, 6)); flickerlamps(C, L, (0, 26, 0), 3); ii = light('AREA', 'ii', (3, 34, 15), 2600, '#dff5ea', 6, target=(12, 16, 11)); path = WALL(1, 10)
    for f in C.all():
        t = C.t(f); y = 6+RUNV*t; P_, dz = gait(t*RUNV/STRIDE_RUN, 1); d.pose(f, (-.8+.5*math.sin(t*3), y, 0), PI, add(P_, dict(neck=(0, 0, 40*smooth(t, .9, 1.15)*(1-smooth(t, 1.5, 1.7))))), dz); put(fl, f, (-.8, y, 0)); IV.crawl(inv, f, -4+17*t, path, head=(-18, 0, -10+10*nz(t*9, 2)), jaw=30, stride=6.4, lift=1.6, height=1.5)
        C.cam.set(f, (-3.2, y+11.5-t*.6, 2.1), (2.6, y-3, lerp(6.6, 7.2, t/2)), 23, roll=.06, shake=.42, t=t*1.7)
@shot('s23', 47.4, 49.35, 'chase', mb=True)
def _(C):
    P, L = downtown(); deadlight(1.5, 100, .85); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: dict(FC.exp('scream'), mo=.16+.07*math.sin(t*20), px=.7), False); fl = follow('fl', 190, '#dff5ea', 3, (-5, 3, 5)); flickerlamps(C, L, (0, 50, 0), 3); ii = follow('ii', 2600, '#dff5ea', 5, (-6, 5, 7)); path = WALL(1, 11.5)
    for f in C.all():
        t = C.t(f); y = 32+RUNV*t; P_, dz = gait(.3+t*RUNV/STRIDE_RUN, 1); d.pose(f, (-1.2, y, 0), PI, add(P_, dict(neck=(-6, 0, -34*smooth(t, .35, .6)*(1-smooth(t, 1.2, 1.45))))), dz); put(fl, f, (-1.2, y, 0)); s = y+2.6+1.2*t; put(ii, f, (11, s, 6), (12, s, 10)); IV.crawl(inv, f, s, path, head=(-22, 30, 20+12*nz(t*9, 5)), jaw=28, stride=6.4, lift=1.6, height=1.5)
        C.cam.set(f, (-10.4, y+2.8+1.2*t, 2.6), (3.0, y+.6, 6.5), 21, roll=-.05, shake=.38, t=t*1.7)
@shot('s24', 49.35, 50.55, 'chase', mb=True)
def _(C):
    """salto de um predio ao outro por cima dele"""
    P, L = downtown(); deadlight(1.6, 20, 1.0); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: dict(FC.exp('scream'), mo=.2), False); fl = follow('fl', 170, '#dff5ea', 3, (-2, 6, 4)); flickerlamps(C, L, (0, 72, 0), 2); ii = light('AREA', 'ii', (0, 72, 10.5), 1500, '#dff5ea', 5, target=(0, 72, 20))
    for f in C.all():
        t = C.t(f); y = 58+RUNV*t; P_, dz = gait(t*RUNV/STRIDE_RUN, 1); d.pose(f, (.4, y, 0), PI, add(P_, dict(neck=(-20, 0, 0))), dz); put(fl, f, (.4, y, 0)); u = min(1, max(0, (t-.12)/.85)); x = lerp(10.6, -10.6, u); z = 14.5+7.5*math.sin(PI*u)-2.5*u; yy = 63+13*u; R = u*PI
        nrm = Vector((-math.cos(R), 0, -math.sin(R)*.8)); M = IV.frame((x, yy, z), -nrm, (-.45*math.sin(R), .75, .25*math.cos(R))); q = {}; po = {}; X = Vector((x, yy, z)); sp = math.sin(PI*u)
        for k, a, b, c in (('aL', 1, 3.6, 2.4), ('aR', -1, 3.9, 1.0), ('lL', 1, -3.0, 1.4), ('lR', -1, -3.6, .6)): tv = Vector((0, 1, 0)); sd = nrm.cross(tv); q[k] = X+tv*b+sd*a*(2.2+1.4*sp)-nrm*(1.3-2.6*sp*(c-.6)*.4); po[k] = nrm+sd*a; q[k+'d'] = tv*(1 if k[0] == 'a' else -.4)-nrm*.6
        inv.pose(f, M, spine=(-14, 0, 14*sp), neck=(-40, 0, 0), head=(-34, 0, 20*sp), jaw=36, limbs=q, poles=po, curl=.3); C.cam.set(f, (-1.6, 80.5, .9), (.2, lerp(66, 71, t/1.2), lerp(10.5, 8.5, t/1.2)), 20, roll=.07-.1*t, shake=.4, t=t*1.7)
@shot('s25', 50.55, 51.7, 'chase', mb=True)
def _(C):
    """visto de dentro do bunker"""
    P, L = downtown(); deadlight(1.6, 20, 1.0); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: dict(FC.exp('scream'), mo=.17+.08*math.sin(t*24)), False); fl = follow('fl', 420, '#ffe6d8', 3, (2.4, 6.5, 6)); light('POINT', 'rd', (0, 110, 8), 700, '#ff3018', .4); light('AREA', 'in', (0, 121, 7), 260, '#ff5030', 3, target=(0, 112, 3)); ii = follow('ii', 1700, '#dff5ea', 4, (3, 8, 7)); path = lambda q: ((-4.3, q, 0), (0, 1, 0), (0, 0, 1))
    for f in C.all():
        t = C.t(f); y = 94+RUNV*1.05*t; P_, dz = gait(.2+t*RUNV/STRIDE_RUN, 1); d.pose(f, (.2, y, 0), PI, P_, dz); put(fl, f, (.2, y, 0)); s = 81+19*t; put(ii, f, (-4.3, s, 0), (-4.3, s, 3)); IV.crawl(inv, f, s, path, head=(-12, 0, 14*nz(t*9, 5)), jaw=34, stride=6.4, lift=1.8, height=3.7, wide=1.35); C.cam.set(f, (1.0, 121-.6*t, 2.5), (-.9, 100, 5.2), 23, roll=.03, shake=.3, t=t*1.7)
def corr(C, T0off=0):
    K = S2.corridor(); world('#0a0d10', '#11161a', '#07090b', .5)
    for l, ph in K['beacons']:
        for f in C.all(): l.rotation_euler = (math.radians(80), 0, ph+C.T(f)*7.5); l.keyframe_insert('rotation_euler', frame=f)
    for i, (m, l) in enumerate(K['strips']):
        for f in C.all(): v = flick(C.T(f), i % 3*9, 1, .7); keyval(l.data, 'energy', f, 110*v); (emkey(m, f, 6*v) if i < 3 else None)
    return K
CEIL = lambda s: ((.5*math.sin(s*.12), s, 9.0), (0, 1, 0), (0, 0, -1))
@shot('s26', 51.7, 53.25, 'corr', mb=True)
def _(C):
    K = corr(C); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: dict(FC.exp('scream'), mo=.17+.08*math.sin(t*24)), False); fl = follow('fl', 240, '#ffd8cc', 2.5, (1.6, 6, 5.4)); V = 17; ir = follow('ir', 420, '#ff6a50', 2.5, (2.2, 2.2, -5))
    for f in C.all():
        t = C.t(f); y = 20+V*t; P_, dz = gait(t*V/STRIDE_RUN, 1); d.pose(f, (-.95, y, 0), PI, P_, dz); put(fl, f, (-.95, y, 0)); s = y-6.8+1.0*t; IV.crawl(inv, f, s, CEIL, head=(-12, 0, 0, 14*nz(t*11, 5)), jaw=36, stride=6.4, lift=1.4, height=1.4, wide=.8); put(ir, f, (0, s, 9), (0, s, 9))
        for D in K['doors']: set_ = smooth(y-D[0], 1.0, 5.2)*.62; S2.set_door(D, f, set_)
        C.cam.set(f, (1.5, y+9.2-t*.5, 3.3), (.15, y-4, 5.5), 23, roll=.05*math.sin(t*5), shake=.40, t=t*1.8)
@shot('s27', 53.25, 54.15, 'corr', mb=True)
def _(C):
    """por cima do monstro: ele encurtando a distancia"""
    K = corr(C); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: 'scream', False); V = 17; ir = follow('ir', 260, '#ff6a50', 3, (0, 5, -4)); fl = follow('fl', 260, '#ffd8cc', 2.5, (-1.6, -5, 6))
    for f in C.all():
        t = C.t(f); y = 90.5+V*t; P_, dz = gait(.4+t*V/STRIDE_RUN, 1); d.pose(f, (.3, y, 0), PI, add(P_, dict(neck=(0, 0, 60*smooth(t, .3, .5)))), dz); put(fl, f, (.3, y, 0)); s = y-11+4.5*t; IV.crawl(inv, f, s, CEIL, head=(-20, 0, 14*nz(t*11, 5)), jaw=36, stride=6.4, lift=1.4, height=1.4, wide=.8); put(ir, f, (0, s, 9), (0, s, 9))
        for D in K['doors']: S2.set_door(D, f, smooth(y-D[0], 7.5, 15)*.7)
        C.cam.set(f, (2.6, s-6.2, 5.2), (-.4, s+7, 6.0), 21, roll=-.10, shake=.42, t=t*1.8)
@shot('s28', 54.15, 55.5, 'corr', mb=True)
def _(C):
    """escorrega pela ultima porta; o braco passa pela fresta; a porta fecha"""
    K = corr(C); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(E((0, 'scream'), (.9, 'scream'), (1.2, 'fear')), False); D = K['doors'][-1]; light('AREA', 'fi', (3.4, 129, 7.4), 300, '#d8ecff', 3, target=(-.5, 121, 3.5)); light('AREA', 'rb', (0, 112, 6), 600, '#ff3a20', 3, target=(0, 121, 5)); light('AREA', 'ia', (2.6, 123.5, 7.6), 150, '#d8ecff', 1.5, target=(0, 121.5, 4.6))
    SL = dict(hiL=(86, 6), hiR=(64, 6), knL=(14,), knR=(58,), waist=(-24,), hips=(-22,), neck=(20,), shL=(-46, 30), shR=(-58, 34), elL=(20,), elR=(26,)); SIT = dict(hiL=(78, 9), hiR=(66, 10), knL=(52,), knR=(76,), anL=(10,), hips=(-14,), waist=(-12,), neck=(12,), shL=(-44, 26), shR=(-52, 28), elL=(10,), elR=(12,))
    for f in C.all():
        t = C.t(f); u = min(1, t/.55); y = 113+11.4*ease_out(u)**.9; sl = smooth(t, .08, .28); P_, dz = gait(t*2, 1); back = 1.0*smooth(t, .60, 1.25)
        d.pose(f, (-1.5, y+back, 0), lerp(PI, .001, smooth(t, .40, .72)), blend(blend(P_, SL, sl), SIT, smooth(t, .46, .8)), lerp(dz, -1.55, sl)); S2.set_door(D, f, smooth(t, .20, .56)*.80+.20*smooth(t, .94, 1.0))
        r = smooth(t, .54, .70)*(1-smooth(t, .88, .96)); s = 101.5+14.6*min(t, .66)/.66-3*smooth(t, .88, 1.0); wv = Vector((.35*nz(t*15, 1), .4*nz(t*17, 2), .5*nz(t*13, 3))); ov = {}
        if t > .40: ov = {'aL': Vector((.05, 117.5, 6.0)).lerp(Vector((.0, 123.2, 4.5))+wv, r), 'aLd': Vector((.2*nz(t*19, 4), 1, -.35)), 'aLp': Vector((.2, -.2, 1))}
        IV.crawl(inv, f, s, CEIL, head=(-16, 0, 0, 14*nz(t*13, 5)), jaw=38, stride=6.4, lift=1.4, height=2.6, wide=.62, over=ov, ok=smooth(t, .40, .56))
        C.cam.set(f, (2.5, 131.2-.6*t, 2.6), (-.35, 121, lerp(3.6, 4.2, t)), 24, roll=.04, shake=.35+.9*max(0, 1-abs(t-1.0)*7), t=t*1.8)

# =============== CENA 6: sala de monitoramento ===============
MAIN = dict(a=W+'/tex/msg204.png', b=W+'/tex/msg001.png')
def mon(C, on=1.0, main='a', seq=None, glow='#a9d8ff', amb=.35):
    K = S2.monitor(W+'/tex/atlas.png', MAIN[main]); world('#0b1116', '#141d24', '#090d11', amb); light('AREA', 'sg', (0, 41, 9), 2400*on, glow, 22, rot=(math.radians(-90), 0, 0), sy=12)
    for s in (-1, 1): light('AREA', 'ss%d' % s, (s*18, 22, 9), 700*on, glow, 22, rot=(0, math.radians(90*s), 0), sy=12)
    for g, m in enumerate(K['mats']):
        for f in C.all(): emkey(m, f, 2.0*on*(1+.10*nz(C.T(f)*6, g))*flick(C.T(f), g*3, 1, .25))
    return K
@shot('s29', 55.5, 57.95, 'mon')
def _(C):
    K = mon(C, .16); d = C.dec(E((0, 'fear'), (.9, 'relief'), (2.4, 'relief')), True); k = light('AREA', 'k', (3.4, 9, 6.5), 210, '#cfe6ff', 3, target=(0, 1, 4)); light('POINT', 'rd', (0, 2.0, 8.2), 200, '#ff3018', .3)
    for f in C.all():
        t = C.t(f); b = math.sin(t*9)*(1-t*.18); P_ = dict(hiL=(24, 7), hiR=(18, 8), knL=(28,), knR=(22,), waist=(13+3.5*b, 0, 0), neck=(-4-3*b+8*(1-smooth(t, .3, .9)), 0, 8*math.sin(t*1.7)), shL=(-6, 24+2*b), shR=(-6, 24+2*b), elL=(14,), elR=(14,), hips=(-8,)); d.pose(f, (0, 1.75, 0), PI, P_, -.16+.05*b); C.cam.set(f, (.9-t*.2, 7.9-t*.35, 4.0), (0, 1.7, 4.45), 36, shake=.06, t=t)
@shot('s30', 57.95, 60.8, 'mon')
def _(C):
    """as telas acendem em onda"""
    K = S2.monitor(W+'/tex/atlas.png', MAIN['c'] if 'c' in MAIN else MAIN['a']); world('#0b1116', '#141d24', '#090d11', .3); d = C.dec(E((0, 'relief'), (.6, 'curious'), (1.6, 'shock')), True); A = light('AREA', 'sg', (0, 41, 9), 0, '#a9d8ff', 22, rot=(math.radians(-90), 0, 0), sy=12); SS = [light('AREA', 'ss%d' % s, (s*18, 22, 9), 0, '#a9d8ff', 22, rot=(0, math.radians(90*s), 0), sy=12) for s in (-1, 1)]; light('AREA', 'k', (3, 3, 9), 160, '#cfe6ff', 3, target=(0, 10, 4))
    for f in C.all():
        t = C.t(f); on = smooth(t, .45, 1.3)
        for g, m in enumerate(K['mats']): emkey(m, f, 2.0*smooth(t, .30+g*.22, .36+g*.22)*(1 if t > 1.6 else flick(t, g*3, 1, .6)))
        emkey(K['main'], f, 2.4*smooth(t, 1.25, 1.32)*flick(t, 40, 1, .3 if t < 1.8 else 0)); keyval(A.data, 'energy', f, 2400*on); [keyval(l.data, 'energy', f, 700*on) for l in SS]; u = 1-smooth(t, 1.5, 2.1); y = 6+3.4*min(t, 1.9); P_, dz = gait(t*.98, 0, .8*u); d.pose(f, (0, y, 0), PI, add(blend(idle(t), P_, u), dict(neck=(-12*on, 0, 26*math.sin(t*1.9)*u))), dz*u); e = smooth(t, .1, 2.8)
        C.cam.set(f, (lerp(-1.2, -3.4, e), lerp(1.2, 1.4, e), lerp(3.8, 7.4, e)), (0, 40, lerp(6.6, 8.6, e)), lerp(28, 20, e), shake=.06, t=t)
def screen(C, png, z0, z1, x0=0.6):
    K = mon(C, 1., png); al = light('AREA', 'al', (0, 38, 16), 900, '#ff2a14', 8, target=(0, 42, 6))
    for f in C.all():
        t = C.t(f); e = smooth(t/C.dur); keyval(al.data, 'energy', f, 1100*(math.sin(C.T(f)*2*PI*1.5) > 0)); emkey(K['main'], f, 2.6*flick(t, 3, 1, .5) if t < .35 else 2.6); C.cam.set(f, (lerp(x0, 0, e), lerp(z0, z1, e), 8.4), (0, 43.7, 9.25), 30, roll=lerp(-.03, .0, e), shake=.06, t=t)
@shot('s31', 60.8, 63.0, 'mon')
def _(C): screen(C, 'a', 21.0, 26.4, 2.4)
@shot('s32', 63.0, 65.1, 'mon')
def _(C): screen(C, 'b', 21.0, 26.6, -2.4)
MINV = lambda s: ((0, 27-s, 18.2), (0, -1, 0), (0, 0, -1))
@shot('s33', 65.1, 67.45, 'mon')
def _(C):
    K = mon(C, .9, 'b'); d = C.dec(E((0, 'worry'), (.55, 'worry'), (.8, 'fear'), (2.2, 'fear')), True); fl = light('AREA', 'k', (-2.4, 27.4, 6.2), 170, '#bfe0ff', 2.6, target=(0, 22, 4.6)); al = light('AREA', 'al', (4, 25, 9), 0, '#ff2a14', 3, target=(0, 22, 4.6)); g = Acc(); g.blob((0, 0, 0), .075, S.GOO(), amp=0, sub=2, sq=(1, 1, 2.4)); dp = g.obj('gota'); sp = Acc(); S.goo(sp, 0, 0, .26, S.GOO(), 3, 0); so = sp.obj('mancha'); so.parent = d.j['waist']; so.location = (.98, -.05, 1.70)
    for f in C.all():
        t = C.t(f); u = smooth(t, 1.05, 2.1); h = smooth(t, .52, .6); key(so, f, scale=(max(.001, h),)*3); key(dp, f, (-.98, 22.05, max(4.3, 9.5-22*max(0, t-.05)**2*1.0) if t < .52 else -5)); keyval(al.data, 'energy', f, 420*(math.sin(C.T(f)*2*PI*1.5) > 0))
        d.pose(f, (0, 22, 0), PI, add(idle(t, .5), dict(neck=(-34*u+4*h*(1-u), 0, 30*smooth(t, .6, .85)*(1-u)), shL=(10*u, 6), shR=(10*u, 6), elL=(20*u,), elR=(20*u,), waist=(-6*u,)))); C.cam.set(f, (lerp(-.9, -.5, t/2.3), 27.2-t*.55, lerp(4.4, 3.5, u)), (0, 22, lerp(4.85, 5.1, u)), 41, shake=.05, t=t)
@shot('s34', 67.45, 69.6, 'mon')
def _(C):
    """a camera sobe devagar ate o teto"""
    K = mon(C, .85, 'b'); inv = IV.Invertido(W+'/inv.npz'); d = C.dec(lambda t: 'fear', False); light('AREA', 'ir', (5, 33, 12), 900, '#a9d8ff', 4, target=(0, 24, 16)); light('AREA', 'ik', (-4, 15, 8), 260, '#c8e4ff', 3, target=(0, 22, 16)); al = light('AREA', 'al', (-7, 26, 13), 0, '#ff2a14', 3, target=(0, 23, 16.5))
    for f in C.all():
        t = C.t(f); keyval(al.data, 'energy', f, 700*(math.sin(C.T(f)*2*PI*1.5) > 0)); j = math.floor(t*10)/10; IV.crawl(inv, f, .4, MINV, head=(-26, 0, 0, ROLL*smooth(j, 1.15, 1.95)+4*nz(t*9, 2)*(t > 1.1)), neck=(-14, 0, 0), jaw=6+26*smooth(t, 1.5, 2.0), height=1.7, wide=1.2); d.pose(f, (0, 22, 0), PI, add(SCARED, dict(neck=(-46+3*nz(t*10, 1), 0, 0)))); u = smooth(t, .05, 1.35)
        C.cam.set(f, (.9, lerp(13.0, 13.6, u), lerp(5.6, 6.8, u)), (0, lerp(24, 23.4, u), lerp(5.6, 15.6, u)), lerp(33, 37, smooth(t, 1.1, 2.1)), shake=.05, t=t)
@shot('s35', 69.6, 70.5, 'mon', mb=True)
def _(C):
    """bote na camera"""
    K = mon(C, .8, 'b'); inv = IV.Invertido(W+'/inv.npz'); light('AREA', 'ir', (4, 30, 12), 900, '#a9d8ff', 4, target=(0, 22, 14)); k = light('AREA', 'ik', (1.5, 11.5, 6), 260, '#d8ecff', 2, target=(0, 20, 13)); light('AREA', 'al', (-6, 20, 10), 700, '#ff2a14', 3, target=(0, 20, 13))
    for f in C.all():
        t = C.t(f); u = smooth(t, .26, .88)**1.3; p = Vector((0, lerp(24.6, 18.4, u), lerp(16.6, 9.3, u))); n = Vector((0, lerp(0, -.5, u), -1)); T = Vector((0, -1, lerp(0, -.55, u))); q = {}; po = {}; cp = Vector((.35, 11.2, 5.9))
        for g, sd, hf, hs in (('aL', 1, 4.2, 2.7), ('aR', -1, 4.6, 2.5), ('lL', 1, -2.6, 1.9), ('lR', -1, -2.6, 1.9)):
            b0 = Vector((sd*hs, 26.2-hf, 18.0)); b1 = (Vector((sd*lerp(3.4, 2.7, u), 13.6, 7.2)) if g[0] == 'a' else p+Vector((sd*2.6, 1.5, 1.6))); q[g] = b0.lerp(b1, u); po[g] = n*1.2*(1-u)+Vector((sd*(1.4+1.5*u), 0, .8*u)); q[g+'d'] = (cp-q[g]).normalized()*u+T*(1-u) if g[0] == 'a' else T*-.3-n
        for k in range(3):                                               # corrige a pelve para a cabeca terminar colada na lente
            inv.pose(f, IV.frame(p, -n, T), spine=(-10, 0, 0), neck=(-34, 0, 0), head=(-34, 0, 0, ROLL), jaw=30+22*u, limbs=q, poles=po, curl=.1, look=(cp, smooth(t, .05, .30), 10*nz(t*17, 2))); h = inv.headpos()
            if k < 2 and u > 0: p = p+(H0.lerp(cp+Vector((-.05, 1.45, .25)), u)-h)*smooth(u, 0, .3)
            elif u == 0: H0 = h.copy(); break
        C.cam.set(f, tuple(cp), tuple(Vector((0, 17, 12.5)).lerp(h, smooth(t, 0, .25))), lerp(46, 21, smooth(t, .18, .75)), roll=.10*u, shake=.06+.3*u, t=t*1.8)
