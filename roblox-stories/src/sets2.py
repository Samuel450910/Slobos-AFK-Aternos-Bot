"""Interiores: beco + passagem, galeria abandonada, corredor subterraneo, sala de monitoramento."""
import math, os
import numpy as np, bpy, skia
from rb import *
from sets import *

def brick(name, c1, c2, mortar, sc=1.0, axis='x'):
    if name in rbM(): return rbM()[name]
    m = mat(name, c1, .85); nt = m.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); c = N.new('ShaderNodeCombineXYZ'); L.new(g.outputs['Position'], s.inputs[0])
    L.new(s.outputs['Y' if axis == 'x' else 'X'], c.inputs[0]); L.new(s.outputs['Z'], c.inputs[1])
    t = N.new('ShaderNodeTexBrick'); t.inputs['Scale'].default_value = sc; t.inputs['Mortar Size'].default_value = .035; t.inputs['Brick Width'].default_value = 1.25; t.inputs['Row Height'].default_value = .5; t.inputs['Bias'].default_value = -.2
    t.inputs['Color1'].default_value = (*srgb(c1), 1); t.inputs['Color2'].default_value = (*srgb(c2), 1); t.inputs['Mortar'].default_value = (*srgb(mortar), 1)
    L.new(c.outputs[0], t.inputs['Vector']); L.new(t.outputs['Color'], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .08; bp.invert = True; L.new(t.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m
def rbM():
    import rb; return rb._M

def crate(a, c, s, r, m, m2):
    a.push(c, rz=r); a.box((0, 0, s/2), (s*.92, s*.92, s*.92), m, .02)
    for x in (-1, 1):
        for y in (-1, 1): a.box((x*s*.45, y*s*.45, s/2), (s*.13, s*.13, s), m2, .02)
        for z in (.06, .94):
            a.box((0, x*s*.45, s*z), (s, s*.12, s*.12), m2, .02); a.box((x*s*.45, 0, s*z), (s*.12, s, s*.12), m2, .02)
        a.box((0, x*s*.462, s/2), (s*1.12, s*.05, s*.12), m2, .01, (0, .75, 0))
    a.pop()

def alley():
    """beco da cidade viva, a noite, terminando na barreira. devolve a chapa que esconde o buraco"""
    a = Acc(); b1 = brick('bk1', '#7d4436', '#64352b', '#3f3a38'); b2 = brick('bk2', '#5b5f6b', '#4a4d58', '#30323a'); K = mat('blk', '#1a1b1f', .5, .3); st = mat('steel', '#5d646c', .4, .7, grime=.4); gr = mat('dump', '#2f6a4a', .5, .2, grime=.5)
    w1 = mat('crw', '#8d6238', .8, grime=.3); w2 = mat('crw2', '#6d4826', .8); fl = mat('afl', '#4b4e55', .55, grime=.5, gcol='#22242a', bump=.4); wat = mat('water', '#0d1118', .04, spec=.8); cb = mat('card', '#b08a5a', .9)
    a.box((-9, -10, 13), (10, 46, 26), b1, 0); a.box((9, -10, 13), (10, 46, 26), b2, 0); a.box((0, -8, -.25), (60, 60, .5), fl, 0)
    for s in (-1, 1):
        a.box((s*4.05, -10, .5), (.3, 46, 1.0), mat('base', '#3a3d44', .8), .04)
        for y in (-27, -14, -3, 6): a.cyl((s*3.7, y, 0), (s*3.7, y, 25), .17, st, n=10); [a.box((s*3.8, y, z), (.5, .5, .2), K, .02) for z in (3, 9, 15, 21)]
        for y in (-22, -9, 2):
            for z in (9.5, 16.5):
                a.box((s*4.0, y, z), (.2, 2.6, 3.2), mat('awin', '#141a26', .1), 0); a.box((s*3.92, y, z-1.7), (.5, 3.0, .25), st, .03); a.box((s*3.95, y, z), (.24, .12, 3.2), K, 0); a.box((s*3.95, y, z), (.24, 2.6, .12), K, 0)
        a.box((s*3.4, -16+s*6, 6.8), (1.1, 1.9, 1.5), mat('ac', '#b9bec0', .5, grime=.4), .08); a.cyl((s*2.83, -16+s*6, 6.8), (s*2.8, -16+s*6, 6.8), .55, K, n=16)
    a.box((-3.96, -9, 9.5), (.1, 2.4, 3.0), mat('litw', '#ffcf86', .5, emit=1.6), 0)
    for z in (6.2, 13):                                                  # escada de incendio
        a.box((3.0, -7, z), (2.0, 6, .12), K, 0); [a.box((2.05, y, z+.7), (.08, .08, 1.4), K, 0) for y in np.linspace(-9.9, -4.1, 7)]; a.box((2.05, -7, z+1.4), (.1, 6, .1), K, 0)
    for q in range(12): a.box((2.6, -9.2+q*.42, 6.4+q*.55), (1.3, .5, .08), K, 0)
    a.push((-2.9, -4.5, 0)); a.box((0, 0, 1.35), (1.9, 4.2, 2.1), gr, .1); a.box((0, 0, 2.5), (2.05, 4.35, .25), K, .06, (0, .1, 0)); [a.box((.98, y, 1.4), (.1, .15, 1.9), gr, .02) for y in (-1.6, -.6, .6, 1.6)]; a.pop()
    bag = mat('bag', '#101114', .28, spec=.6)
    for i, (x, y, r) in enumerate([(-2.6, -8, .95), (-3.0, -9.3, .8), (3.0, -1.2, .9), (2.7, 0.2, .75), (-3.1, .2, .8)]): a.blob((x, y, r*.75), r, bag, i, .16, 3, (1, 1, .9)); a.cyl((x, y, r*1.45), (x+.1, y, r*1.9), .16, bag, .28, 7)
    crate(a, (2.75, 8.9, 0), 2.2, .15, w1, w2); crate(a, (2.9, 9.0, 2.2), 1.7, -.3, w1, w2); crate(a, (3.1, 5.8, 0), 1.5, .5, w1, w2)
    for i, (x, y, r) in enumerate([(-.6, -14, 1.7), (1.2, -5, 1.3), (-.9, 2.5, 1.5), (.8, 8.6, .9)]): goo(a, x, y, r, wat, 30+i, .015)
    for y, z in ((-18, 17), (-6, 19), (3, 15)): a.cyl((-4, y, z), (0, y+1, z-1.3), .04, K, n=5); a.cyl((0, y+1, z-1.3), (4, y+2, z+.4), .04, K, n=5)
    for i, (y, z) in enumerate([(-12, 3.6), (-10.6, 3.9), (4.5, 3.5)]): a.box((-3.98, y, z), (.05, 1.1, 1.5), cb if i % 2 else mat('post', '#c9c2ad', .9), 0, (.06*(-1)**i, 0, 0))
    a.box((3.7, 1.0, 8.2), (.7, .3, .3), K, .03); a.cyl((3.2, 1.0, 8.25), (3.2, 1.0, 7.75), .22, K, .55, 14); a.blob((3.2, 1.0, 7.75), .26, mat('bulb', '#ffd59a', .3, emit=22), amp=0, sub=2)
    a.obj('alley'); barrier_seg(14, 40, 60, (3.3, 5.6)); tunnel(16, 12)
    s = Acc(); cg = mat('sheet', '#8a5a3c', .5, .5, grime=.7, gcol='#3a2417')
    for i in range(16): s.box((-1.9+i*.253, (.10 if i % 2 else -.02), 3.0), (.262, .10, 6.0), cg, .02)
    s.box((0, -.1, 5.1), (4.1, .1, .25), cg, .02); s.box((0, -.1, .8), (4.1, .1, .25), cg, .02); o = s.obj('sheet'); o.location = (0, 11.2, 0); o.rotation_euler = (-.10, 0, 0); return o

def tunnel(y0, L, ex=0, z0=0):
    a = Acc(); c = mat('tun', '#454c50', .8, grime=.7, bump=.4); s = mat('tunr', '#2a2f33', .5, .5)
    for x in (-1, 1): a.box((x*1.95, y0+L/2, 3.0), (.6, L, 6.6), c, 0)
    a.box((0, y0+L/2, 6.2), (4.4, L, .6), c, 0); a.box((0, y0+L/2, -.2), (4.4, L, .5), c, 0)
    for y in np.arange(y0, y0+L, 2.0): [a.box((x*1.6, y, 2.95), (.22, .3, 5.9), s, .03) for x in (-1, 1)]; a.box((0, y, 5.8), (3.3, .3, .22), s, .03)
    a.cyl((-1.45, y0, 5.3), (-1.45, y0+L, 5.3), .12, s, n=8); a.cyl((-1.45, y0, 4.9), (-1.45, y0+L, 4.9), .08, s, n=8); return a.obj('tunnel')

def curtain(name, c, w, h, rz, m, seed=0, folds=9, tear=.5):
    n, k = 90, 16; rg = np.random.default_rng(seed); V = []; uv = []; ph = rg.random(4)*6
    for j in range(k+1):
        v = j/k
        for i in range(n+1):
            u = i/n; y = .30*math.sin(u*folds*2*math.pi+ph[0]+.6*math.sin(v*3))*(.45+.75*v)+.12*math.sin(u*31+ph[1]); z = -h*v*(1-tear*.30*max(0, math.sin(u*7+ph[2]))*(v > .8))
            V.append(((u-.5)*w+.10*math.sin(v*5+u*14), y, z)); uv.append((u, v))
    F = [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(k) for i in range(n)]
    o = meshobj(name, V, F, m, uv, True); o.location = c; o.rotation_euler = (0, 0, rz); return o

def gallery(flick=None):
    """loja abandonada: teto em grade, lampadas fluorescentes e lencois pendurados (referencia do monstro)"""
    H = 11.; a = Acc(); wl = mat('gw', '#8f9a90', .85, grime=.75, gcol='#2b332d', scale=.6, bump=.2); fl = mat('gf', '#7f897f', .32, grime=.8, gcol='#20261f', scale=.8); T = mat('gt', '#59625b', .6, .3); pn = mat('gp', '#a3ada2', .9, grime=.7, gcol='#39423a'); dk = mat('gd', '#0a0d0b', .95); K = mat('blk', '#14161a', .5)
    a.box((0, 22, -.25), (20, 50, .5), fl, 0); a.box((-9.3, 22, H/2), (.6, 50, H), wl, 0); a.box((9.3, 22, H/2), (.6, 50, H), wl, 0); a.box((0, 47, H/2), (20, .6, H), wl, 0); a.box((0, 22, H+3.4), (20, 50, .4), dk, 0)
    for s in (-1, 1): a.box((s*6.4, -2.6, H/2), (7.4, .6, H), wl, 0)
    a.box((0, -2.6, 9), (6, .6, 4.2), wl, 0); [a.box((s*2.75, -2.6, 3.4), (.35, .8, 7), T, .05) for s in (-1, 1)]
    for x in np.arange(-9, 9.1, 3): a.box((x, 22, H), (.16, 50, .18), T, 0); a.box((x+1.5, 22, .012), (.06, 50, .02), dk, 0)
    rg = np.random.default_rng(12)
    for i, y in enumerate(np.arange(-2, 47, 3)):
        a.box((0, y, H), (18.6, .16, .18), T, 0); a.box((0, y+1.5, .012), (18.6, .06, .02), dk, 0)
        for x in np.arange(-7.5, 8, 3):
            if rg.random() < .72 and not (abs(x) < 4 and 20 < y < 30): a.box((x, y+1.5, H+.08), (2.86, 2.86, .08), pn, 0, (rg.uniform(-.02, .02), rg.uniform(-.02, .02), 0))
            elif rg.random() < .5: a.box((x+.6, y+1.5, H-.9), (.08, 2.6, 2.4), pn, 0, (rg.uniform(-.5, .5), rg.uniform(.2, .9), 0))
        if i % 2: a.cyl((rg.uniform(-6, 6), y, H+2), (rg.uniform(-6, 6), y+.5, H-rg.uniform(.5, 2.4)), .035, K, n=5)
    for i, (x, y, r) in enumerate([(-1.5, 24, 2.3), (1.5, 21, .9), (-4, 27, 1.1), (3, 30, 1.4), (-7, 10, 1.2), (4, 8, .6)]): goo(a, x, y, r, GOO(), i, .02)
    for x, y in ((6.2, 6), (6.0, 17), (-6.0, 34), (5.6, 33)):
        a.box((x, y, 1.5), (3.0, 4.2, .2), T, .03); [a.box((x+i*1.3, y+j*1.9, .75), (.15, .15, 1.5), T, 0) for i in (-1, 1) for j in (-1, 1)]
        for _ in range(5): q = rg.uniform(.4, .9); a.box((x+rg.uniform(-1, 1), y+rg.uniform(-1.6, 1.6), 1.6+q/2), (q*.8, q*.8, q), K, .05, (0, 0, rg.uniform(0, 3)))
    a.obj('gallery'); sh = mat('sheetc', '#c3cbbf', .9, grime=.6, gcol='#4a524a', scale=1.4)
    for i, (x, y, w, r, h) in enumerate([(8.6, 6, 13, math.pi/2, 10.6), (8.6, 20, 13, math.pi/2, 10.4), (8.5, 34, 14, math.pi/2, 10.6), (6.0, 26.5, 5.5, .15, 9.6), (-6.4, 40, 6, -.1, 10.4), (2, 43.5, 13, 0, 10.6), (-8.7, 32, 12, math.pi/2, 10.4)]): curtain('cur%d' % i, (x, y, H-.1), w, h, r, sh, i, w*.85)
    for x, y in ((6.0, 33), (6.2, 6)): 
        t = Acc(); t.blob((x, y, 1.3), 2.35, sh, 4, .10, 3, (.80, 1.05, .62)); t.obj('cloth')
    tubes = []
    for i, (x, y) in enumerate([(-4.5, 3), (3, 9), (-4.5, 15), (4.5, 22), (-4.5, 28), (3, 36)]):
        m = mat('tube%d' % i, '#ffffff', .4, emit=9, ecol='#e6fff0'); b = Acc(); b.box((x, y, H-.35), (.95, 5.0, .22), T, .03); b.box((x-.2, y, H-.50), (.2, 4.7, .14), m, .03); b.box((x+.2, y, H-.50), (.2, 4.7, .14), m, .03); b.obj('tb%d' % i)
        l = light('AREA', 'tl%d' % i, (x, y, H-.62), 190, '#dcf5e6', .9, rot=(0, 0, 0), sy=4.6); tubes.append((m, l))
    im = claw_png(W+'/tex/claw.png'); cm = imgmat('claw', im, .55, alpha=True, spec=.2); quadimg('claws', (-8.97, 12.5, 5.4), 6.2, 10.6, cm, math.pi/2, math.pi/2)
    im2 = claw_png(W+'/tex/claw2.png', 900, 1900, 8, 11); cm2 = imgmat('claw2', im2, .55, alpha=True, spec=.2); q = quadimg('claws2', (-3.6, 17.2, H-.06), 5.6, 11.5, cm2, math.pi, 0); q.rotation_euler = (math.pi, 0, math.radians(148))
    return tubes

def corridor(L=132, doors=(24, 48, 72, 96), final=120):
    H, X = 9.0, 4.6; a = Acc(); wl = mat('cw', '#6b7479', .5, .4, grime=.6, gcol='#22282b', scale=.5); rb_ = mat('cr', '#2f363b', .45, .6); fl = mat('cf', '#4c5357', .28, .3, grime=.6, gcol='#1b1f21'); hz = mat('chz', '#c8921c', .6); K = mat('blk', '#14161a', .5); gt = mat('cgt', '#22272a', .5, .6)
    a.box((0, L/2, -.25), (2*X, L, .5), fl, 0); a.box((0, L/2, H+.25), (2*X, L, .5), wl, 0)
    for s in (-1, 1):
        a.box((s*(X+.25), L/2, H/2), (.5, L, H), wl, 0); a.box((s*(X-.1), L/2, 1.1), (.25, L, .3), hz, .02)
        for k, (z, r) in enumerate(((7.9, .22), (7.4, .15), (7.05, .1))): a.cyl((s*(X-.35), 0, z), (s*(X-.35), L, z), r, rb_ if k else gt, n=10)
        a.box((s*3.0, L/2, .02), (.18, L, .03), hz, 0)
    for y in np.arange(0, L, 6):
        for s in (-1, 1): a.box((s*(X-.2), y, H/2), (.5, .8, H), rb_, .08); a.box((s*(X-.05), y+3, 4.4), (.2, 3.6, 3.4), gt, .08); a.box((s*(X-.18), y+3, 4.4), (.1, 2.9, 2.7), wl, .05)
        a.box((0, y, H-.2), (2*X, .8, .5), rb_, .08); a.box((0, y+3, .02), (5.4, 1.6, .04), gt, 0)
    a.obj('corr'); D = []; dm = mat('door', '#7a838a', .38, .65, grime=.4); red = mat('dred', '#ff2412', .4, emit=7)
    for i, y in enumerate(list(doors)+[final]):
        f = Acc(); [f.box((s*(X-.45), y, H/2), (1.0, 1.5, H), rb_, .1) for s in (-1, 1)]; f.box((0, y, H-.6), (2*X, 1.5, 1.4), rb_, .1); f.box((0, y-.8, H-.75), (2.6, .12, .4), red, .03); f.obj('dfr%d' % i); pr = []
        for s in (-1, 1):
            p = Acc(); p.box((s*2.05, 0, 3.9), (4.1, .7, 7.9), dm, .08); [p.box((s*2.05, -.38, z), (3.3, .14, 1.5), gt, .06) for z in (1.6, 3.9, 6.2)]
            for q in range(6): p.box((s*.18, -.40, .9+q*1.2), (.36, .10, .5), hz, .01, (0, .5*s, 0))
            o = p.obj('dr%d%d' % (i, s)); o.location = (s*4.0, y, 0); pr.append((o, s))
        D.append((y, pr))
    bk = []
    for i, y in enumerate(np.arange(8, L, 12)):
        b = Acc(); b.box((0, y, H-.55), (.9, .9, .25), K, .05); b.cyl((0, y, H-.7), (0, y, H-1.15), .30, red, .26, 14); b.obj('bk%d' % i)
        l = light('SPOT', 'rl%d' % i, (0, y, H-1.0), 1500, '#ff2a14', .3, rot=(math.radians(80), 0, i*1.3), spot=1.7, blend=.7); bk.append((l, i*1.3))
        light('POINT', 'rp%d' % i, (0, y, H-1.7), 60, '#ff3a20', .35)
    strips = []
    for i, y in enumerate(np.arange(3, L, 12)):
        m = mat('cst%d' % (i % 3), '#ffffff', .4, emit=6, ecol='#d8efff'); b = Acc(); b.box((0, y, H-.06), (2.2, .5, .1), m, .02); b.obj('st%d' % i); strips.append((m, light('AREA', 'cl%d' % i, (0, y, H-.2), 110, '#cfe6ff', 2.2, rot=(0, 0, 0), sy=.5)))
    return dict(doors=D, beacons=bk, strips=strips, H=H, X=X)
def set_door(D, f, k):
    """k 0 aberta .. 1 fechada"""
    for o, s in D[1]: key(o, f, loc=(s*lerp(4.0, 0, k), D[0], 0))

def monitor(atlas, main=None, n=(4, 4)):
    """sala gigantesca com centenas de telas"""
    H, X, Y = 21., 21., 46.; a = Acc(); wl = mat('mw', '#30383e', .5, .4, grime=.4); fl = mat('mf', '#2c3338', .14, .3); rb_ = mat('mr', '#1b2024', .45, .6); K = mat('blk2', '#0f1114', .5); hz = mat('chz', '#c8921c', .6); ds = mat('desk', '#454e55', .4, .5)
    a.box((0, Y/2, -.25), (2*X, Y+4, .5), fl, 0); a.box((0, Y/2, H+.3), (2*X, Y+4, .5), K, 0); a.box((0, Y+1, H/2), (2*X, .5, H), K, 0)
    for s in (-1, 1): a.box((s*(X+.2), Y/2, H/2), (.5, Y+4, H), wl, 0); a.box((s*12.3, -.5, H/2), (17, .8, H), wl, 0)
    a.box((0, -.5, 14.5), (8, .8, 13), wl, 0); a.box((0, .0, 8.3), (8.4, .5, .5), hz, .03)
    for s in (-1, 1): a.box((s*4.0, 0, 4), (.6, .7, 8.4), rb_, .06); a.box((s*1.95, -.4, 4), (3.9, .5, 8), mat('door', '#7a838a', .38, .65, grime=.4), .05)
    for y in np.arange(3, Y, 6): a.box((0, y, H-1.2), (2*X, .7, 1.4), rb_, .06); [a.box((0, y, H-1.95), (2*X, 1.1, .16), rb_, 0)]
    for x in (-14, -7, 0, 7, 14): a.box((x, Y/2, H-.9), (.6, Y, .8), rb_, .05); a.cyl((x+1.5, 0, H-2.3), (x+1.5, Y, H-2.3), .22, K, n=8)
    rg = np.random.default_rng(3)
    for i in range(40): x, y = rg.uniform(-16, 16), rg.uniform(6, 42); a.cyl((x, y, H-1), (x+rg.uniform(-1, 1), y+rg.uniform(-1, 1), H-rg.uniform(2.2, 5)), .05, K, n=5)
    for x in (-13, -6.5, 0, 6.5, 13):                                     # mesas de controle
        a.push((x, 34 if abs(x) < 10 else 32, 0), rz=-x*.03); a.box((0, 0, 1.3), (5.6, 2.2, 2.6), ds, .1); a.box((0, -.9, 2.75), (5.6, 1.6, .2), rb_, .04, (.25, 0, 0)); [a.box((q*.42-2.3, -1.0+.3*(q % 3), 2.88+.08*(q % 3)), (.26, .2, .1), mat('bt%d' % (q % 4), ('#ff4a30', '#37e06a', '#ffd23a', '#56b8ff')[q % 4], .4, emit=2.0), .02, (.25, 0, 0)) for q in range(12)]
        a.box((0, -3.0, .9), (1.5, 1.5, .25), K, .08); a.box((0, -3.7, 2.1), (1.5, .25, 2.2), K, .08); a.cyl((0, -3, 0), (0, -3, .9), .15, K, n=8); a.pop()
    a.obj('room'); S = []                                                 # telas: uv sorteia um tile do atlas
    G = [[[], [], []] for _ in range(4)]; fr = Acc(); nx, ny = n; k = 0
    def scr(c, w, h, r, g, tile=None):
        nonlocal k; R = rotm(rz=r); q = np.array([(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)]) @ R.T+np.array(c); V, F, U = G[g]; o = len(V); V += q.tolist(); F.append((o, o+1, o+2, o+3)); t = tile if tile is not None else rg.integers(nx*ny); i, j = t % nx, t//nx
        U += [((i+u*.98+.01)/nx, 1-(j+1-v*.98-.01)/ny) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]; b = R @ np.array([0, .12, 0]); fr.box(np.array(c)+b, (w+.2, .2, h+.2), K, .03, (0, 0, r)); k += 1
    cols = 19
    for i in range(cols):
        th = (i-(cols-1)/2)*.080; x = math.sin(th)*27.5; y = 44-(math.cos(th*1.0)-1)*-27.5*-1; y = 44-27.5*(1-math.cos(th))
        for j in range(10):
            z = 3.2+j*1.62
            if abs(x) < 6.6 and 5.0 < z < 13.4: continue
            scr((x, y, z), 2.05, 1.42, -th, (i*7+j*3) % 4)
    for s in (-1, 1):
        for i in range(11):
            for j in range(7): scr((s*20.6, 7+i*3.1, 3.6+j*2.0), 2.7, 1.75, -s*math.pi/2, (i*5+j) % 4)
    mats = []
    for g in range(4):
        m = imgmat('scr%d' % g, atlas, .2, emit=2.0); V, F, U = G[g]; meshobj('scr%d' % g, V, F, m, U); mats.append(m)
    fr.box((0, 43.9, 9.25), (12.6, .3, 7.6), K, .1); fr.obj('frames')
    mm = None
    if main: mm = imgmat('main', main, .2, emit=2.4); quadimg('main', (0, 43.70, 9.25), 12.0, 7.0, mm)
    return dict(mats=mats, main=mm, H=H, count=k)

def bunker(y=112, x=0):
    """entrada da instalacao no fim da rua"""
    a = Acc(); c = mat('bkc', '#5c645f', .85, grime=.8, bump=.3); s = mat('bks', '#262c2e', .5, .5); hz = mat('chz', '#c8921c', .6); red = mat('dred', '#ff2412', .4, emit=7)
    for q in (-1, 1): a.box((x+q*6.5, y+4, 5.5), (7, 9, 11), c, .15); a.box((x+q*3.1, y-.6, 4), (.7, .6, 8), s, .06); a.box((x+q*9, y-4, 1.6), (3.4, 1.2, 3.2), c, .2)
    a.box((x, y+4, 10), (8, 9, 4), c, .15); a.box((x, y-.6, 8.2), (7, .6, .8), hz, .05); a.box((x, y-.7, 9.4), (1.6, .5, .6), red, .08); a.box((x, y+30, 4), (30, .5, 14), s, 0)
    return a.obj('bunker')
