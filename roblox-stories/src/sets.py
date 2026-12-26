"""Cenarios. A cidade viva e a abandonada usam a MESMA planta: so mudam materiais, luz e destruicao."""
import math, os
import numpy as np, bpy, skia
from rb import *

FONT = os.path.join(W, 'LilitaOne-Regular.ttf')
def _tf(sz, path=None): return skia.Font(skia.Typeface.MakeFromFile(path or FONT), sz)
def sign_png(path, lines, w, h, bg=(196, 190, 172), fg=(150, 18, 14), sz=70, border=True, grunge=0, stripes=False, seed=1, screen=False):
    sf = skia.Surface(w, h); c = sf.getCanvas(); c.clear(skia.Color(*bg)); P = skia.Paint(AntiAlias=True, Color=skia.Color(*fg))
    if stripes:
        for x in range(-h, w+h, 60):
            for y0, y1 in ((0, 34), (h-34, h)):
                q = skia.Path(); q.addPoly([skia.Point(x, y1), skia.Point(x+30, y1), skia.Point(x+30+(y1-y0), y0), skia.Point(x+(y1-y0), y0)], True); c.drawPath(q, skia.Paint(AntiAlias=True, Color=skia.Color(20, 18, 16)))
    if border: c.drawRect(skia.Rect.MakeXYWH(14, 14, w-28, h-28), skia.Paint(AntiAlias=True, Color=skia.Color(*fg), Style=skia.Paint.kStroke_Style, StrokeWidth=9))
    y = (h-sum(s if isinstance(l, tuple) else sz for l, s in [(l, l[1] if isinstance(l, tuple) else sz) for l in lines])*1.12)/2
    for l in lines:
        t, s = l if isinstance(l, tuple) else (l, sz); f = _tf(s); y += s*1.0; c.drawString(t, (w-f.measureText(t))/2, y, f, P); y += s*.12
    if grunge:
        rg = np.random.default_rng(seed)
        for _ in range(int(260*grunge)):
            x, yy, r = rg.uniform(0, w), rg.uniform(0, h), rg.uniform(1, 9); c.drawCircle(x, yy, r, skia.Paint(AntiAlias=True, Color=skia.Color(50, 34, 22, int(rg.uniform(20, 120)))))
        for _ in range(int(26*grunge)):
            x = rg.uniform(0, w); c.drawRect(skia.Rect.MakeXYWH(x, rg.uniform(0, h*.6), rg.uniform(2, 9), rg.uniform(30, h*.6)), skia.Paint(AntiAlias=True, Color=skia.Color(70, 38, 18, int(rg.uniform(20, 90)))))
    sf.makeImageSnapshot().save(path, skia.kPNG); return path

def claw_png(path, w=900, h=1500, seed=4, hands=9):
    """marcas pretas de maos e garras subindo pela parede"""
    rg = np.random.default_rng(seed); sf = skia.Surface(w, h); c = sf.getCanvas(); c.clear(0); K = lambda a: skia.Paint(AntiAlias=True, Color=skia.Color(6, 6, 8, a))
    def hand(x, y, s, rot, m):
        c.save(); c.translate(x, y); c.rotate(rot); c.scale(s*m, s); c.drawOval(skia.Rect.MakeXYWH(-34, -30, 68, 84), K(238))
        for i, (a, l) in enumerate(((-30, 118), (-11, 150), (8, 146), (27, 116), (72, 84))):
            c.save(); c.translate(0, 4); c.rotate(a); p = skia.Path(); p.moveTo(-10, -14); p.lineTo(-8, -l*.7); p.lineTo(0, -l); p.lineTo(8, -l*.7); p.lineTo(10, -14); p.close(); c.drawPath(p, K(238)); c.drawCircle(0, -l*.55, 11, K(238)); c.restore()
        for _ in range(5): x0 = rg.uniform(-28, 28); c.drawRect(skia.Rect.MakeXYWH(x0, 36, rg.uniform(3, 8), rg.uniform(50, 190)), K(225))
        c.restore()
    for i in range(hands): hand(w*(.32 if i % 2 else .68)+rg.uniform(-40, 40), h*(.93-i*.92/hands), rg.uniform(1.0, 1.25), rg.uniform(-16, 16), 1 if i % 2 else -1)
    for _ in range(7):
        x, y = rg.uniform(60, w-160), rg.uniform(60, h-300)
        for j in range(4): p = skia.Path(); p.moveTo(x+j*26, y); p.quadTo(x+j*26-22, y+120, x+j*26-46, y+rg.uniform(190, 280)); c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(8, 8, 10, 230), Style=skia.Paint.kStroke_Style, StrokeWidth=float(rg.uniform(5, 11)), StrokeCap=skia.Paint.kRound_Cap))
    for _ in range(90): c.drawCircle(rg.uniform(0, w), rg.uniform(0, h), rg.uniform(1, 9), K(210))
    sf.makeImageSnapshot().save(path, skia.kPNG); return path

def goo(a, x, y, r, m, seed=0, z=.03):
    """poca preta irregular"""
    rg = np.random.default_rng(seed); n = 40; t = np.linspace(0, 2*np.pi, n, endpoint=False); k = 1+.22*np.sin(t*3+rg.random()*6)+.16*np.sin(t*5+rg.random()*6)+.10*np.sin(t*9+rg.random()*6)
    v = [(x, y, z+.03)]+[(x+math.cos(q)*r*j, y+math.sin(q)*r*j*.8, z) for q, j in zip(t, k)]; a.add(v, [(0, i+1, (i+1) % n+1) for i in range(n)], m, True)
    for _ in range(6): q = rg.uniform(0, 6.28); d = r*rg.uniform(1.3, 1.9); a.blob((x+math.cos(q)*d, y+math.sin(q)*d*.8, z), rg.uniform(.05, .22)*r, m, amp=0, sub=2, sq=(1, 1, .12))
def GOO(): return mat('goo', '#050506', .12, spec=.7, coat=.6)

class Pal:
    ALIVE = dict(grass='#3fae3a', road='#5a5e68', walk='#cfd3d8', curb='#eceef0', line='#ffffff', trim='#ffffff', roof='#e8562a', blue='#3f9be8', tan='#f2a950', green='#58c063', pink='#f07f8e', yel='#ffd23f',
                 door='#1f8f78', wood='#8f5a33', glass='#8fdcff', leaf='#2f9e35', leaf2='#4fc24a', black='#23252b', fence='#ffffff', mail='#2468d8', red='#e8302a', conc='#b4bac0', tire='#1a1a1e', c1='#e8362f', c2='#2f7df0', c3='#f8f8f8', c4='#ffbe1f', chrome='#c8ced4', brick='#b8553f', tow1='#7fc3ee', tow2='#f0dfba', tow3='#a9c8e0')
    def __init__(s, dead): s.d = dead
    def __call__(s, n, **k):
        c = s.ALIVE[n]
        st = dict(grass=1, leaf=0).get(n, 0)
        if s.d:
            q = np.array([int(c[i:i+2], 16) for i in (1, 3, 5)], float); g = q.mean(); q = np.clip((g+(q-g)*.58)*.62*np.array([.86, .98, 1.06])+np.array([4, 8, 12]), 0, 255)
            if n == 'glass': q = np.array([18, 26, 34.])
            if n in ('grass', 'leaf', 'leaf2'): q = np.array([72, 84, 52.])*(1 if n == 'grass' else .78)
            return mat('d_'+n, '#%02x%02x%02x' % tuple(int(x) for x in q), .45 if n != 'glass' else .12, grime=.7 if n not in ('glass', 'black', 'tire') else 0, stud=st, **k)
        return mat('a_'+n, c, .10 if n == 'glass' else .38, stud=st, **k)

def window(a, P, c, w, h, nrm, rg, fancy=True):
    """nrm: 0=-Y 1=+X 2=+Y 3=-X"""
    a.push(c, rz=nrm*math.pi/2); T = P('trim'); a.box((0, .02, 0), (w, .10, h), P('glass'), 0)
    for x in (-1, 1): a.box((x*w/2, -.05, 0), (.16, .22, h+.3), T, .03)
    for z in (-1, 1): a.box((0, -.05, z*h/2), (w+.34, .24, .18), T, .03)
    if fancy: a.box((0, -.03, 0), (.08, .14, h), T, 0); a.box((0, -.03, h*.12), (w, .14, .08), T, 0)
    if P.d and rg.random() < .45:
        for q in range(rg.integers(1, 4)): a.box((0, -.16, rg.uniform(-h*.35, h*.35)), (w+.5, .08, .34), P('wood'), .02, (0, rg.uniform(-.35, .35), 0))
    elif not P.d and fancy:
        for x in (-1, 1): a.box((x*w*.36, .0, 0), (w*.2, .06, h*.94), mat('curt', '#dfe9f2', .8), 0)
    a.pop()

def house(P, kind, seed):
    """frente voltada para -Y; origem no centro da frente, no chao"""
    a = Acc(); rg = np.random.default_rng(seed); col = P({0: 'blue', 1: 'tan', 2: 'green', 3: 'pink', 4: 'yel'}[kind]); T = P('trim'); R = P('roof')
    two = kind in (0, 3); w, d = (11, 11) if two else (13, 10); H = 11.2 if two else 6.4
    a.box((0, d/2, H/2+.4), (w, d, H), col, .03); a.box((0, d/2, .3), (w+.4, d+.4, .6), P('conc'), .05)
    for z in np.arange(1.2, H, .75): a.box((0, -.012, z), (w-.3, .05, .05), T if False else col, 0)
    for x in (-1, 1):
        for y in (0, d): a.box((x*w/2, y, H/2+.4), (.5, .5, H), T, .05)
    a.box((0, d/2, H+.4), (w+.9, d+.9, .35), T, .05); rh = 4.2 if two else 3.8
    a.gable((0, d/2, H+.55), (w, d, rh), R, .9, 'y'); a.gable((0, d/2, H+.45), (w-.2, d+.2, rh-.3), col, 0, 'y')
    for q in range(9):                                                   # fileiras de telha
        u = (q+.5)/9; x = (w/2+.9)*(1-u); z = H+.55+rh*u
        for sd in (-1, 1): a.box((sd*x, d/2, z+.05), (.14, d+1.9, .10), R, .02, (0, sd*math.atan2(rh, w/2+.9), 0))
    a.box((w*.28, d*.65, H+rh*.75), (1.2, 1.2, 3.4), P('brick'), .05); a.box((w*.28, d*.65, H+rh*.75+1.7), (1.5, 1.5, .3), P('conc'), .04)
    window(a, P, (0, -.95, H+rh*.36), 1.5, 1.6, 0, rg)
    # varanda com pilares, igual a referencia
    pw = w if kind != 1 else w*.6; px = 0 if kind != 1 else -w*.2
    a.box((px, -1.9, .35), (pw+.6, 3.9, .7), P('wood') if kind != 2 else P('conc'), .05); a.box((px, -1.9, 5.45), (pw+1, 4.3, .4), T, .06)
    a.gable((px, -1.9, 5.62), (pw+.6, 3.9, 1.3), R, .5, 'x')
    for x in np.linspace(-pw/2+.2, pw/2-.2, 4): a.box((px+x, -3.6, 3.0), (.55, .55, 4.8), T, .06); a.box((px+x, -3.6, .95), (.8, .8, .5), T, .06); a.box((px+x, -3.6, 5.1), (.8, .8, .3), T, .05)
    xs = np.linspace(-pw/2+.2, pw/2-.2, 4)
    for i in (0, 2):
        x0, x1 = xs[i], xs[i+1]; a.box((px+(x0+x1)/2, -3.6, 1.9), (x1-x0, .2, .18), T, .03)
        for x in np.linspace(x0+.3, x1-.3, 6): a.box((px+x, -3.6, 1.3), (.14, .14, 1.2), T, 0)
    for q in range(3): a.box((px, -4.1-q*.5, .5-q*.2), (2.4, .6, .25), P('conc'), .04)
    a.box((px, -.10, 2.75), (1.9, .25, 4.1), P('door'), .05); a.box((px, -.06, 2.85), (2.4, .2, 4.5), T, .05); a.blob((px+.65, -.28, 2.7), .11, P('chrome'), amp=0, sub=2)
    for x in ((-w*.32, w*.32) if kind != 1 else (w*.28,)): window(a, P, (x, -.05, 3.2), 2.0, 2.5, 0, rg)
    if two:
        for x in (-w*.3, 0, w*.3): window(a, P, (x, -.05, 8.7), 1.8, 2.3, 0, rg)
    for s in (1, 3):
        for y in (d*.3, d*.7):
            for z in ((3.2, 8.7) if two else (3.2,)): window(a, P, ((w/2+.05)*(1 if s == 1 else -1), y, z), 1.7, 2.2, s, rg)
    return a

def tower(P, k, w, d, h, seed):
    a = Acc(); rg = np.random.default_rng(seed); a.box((0, 0, h/2), (w, d, h), P('tow%d' % (k % 3+1)), .1); g = P('glass'); n = max(2, int(w/3.2)); m = max(2, int(d/3.2))
    for z in np.arange(3, h-2, 3.6):
        for i in range(n):
            x = (i-(n-1)/2)*3.2
            for sy in (-1, 1): a.box((x, sy*d/2, z), (2.1, .2, 2.2), g, 0)
        for i in range(m):
            y = (i-(m-1)/2)*3.2
            for sx in (-1, 1): a.box((sx*w/2, y, z), (.2, 2.1, 2.2), g, 0)
    a.box((0, 0, h+.4), (w+.8, d+.8, .8), P('conc'), .1); a.box((w*.2, 0, h+2), (3, 3, 3), P('conc'), .1); a.cyl((-w*.2, 0, h), (-w*.2, 0, h+7), .12, P('black'), n=6); a.cyl((-w*.3, d*.2, h+.8), (-w*.3, d*.2, h+3.4), 1.3, P('wood'), n=12)
    return a

def car(P, c, van=False):
    a = Acc(); C = P(c); K = P('black'); G = P('glass'); a.box((0, 0, 1.35), (4.0, 9.0, 1.3), C, .28); a.box((0, 0, .85), (3.8, 8.6, .5), K, .1)
    if van: a.box((0, .7, 2.9), (3.8, 7.2, 2.4), C, .3); a.box((0, -2.85, 3.0), (3.2, .3, 1.3), G, .05)
    else:
        a.box((0, .5, 2.45), (3.5, 4.4, 1.3), C, .35); a.box((0, -1.72, 2.45), (2.9, .12, .95), G, .03, (-.35, 0, 0)); a.box((0, 2.70, 2.45), (2.9, .12, .9), G, .03, (.3, 0, 0))
        for s in (-1, 1):
            for y in (-.5, 1.4): a.box((s*1.75, y, 2.5), (.1, 1.6, .8), G, .02)
    for s in (-1, 1):
        for y in (-2.8, 2.8): a.cyl((s*1.55, y, .8), (s*2.08, y, .8), .82, P('tire'), n=18); a.cyl((s*2.06, y, .8), (s*2.13, y, .8), .45, P('chrome'), n=12)
        a.box((s*1.35, -4.5, 1.5), (.8, .12, .45), mat('headl', '#fff6d8', .3, emit=0 if P.d else .4), .03); a.box((s*1.4, 4.5, 1.5), (.7, .12, .4), P('red'), .03)
    a.box((0, -4.55, 1.05), (3.9, .25, .35), P('chrome'), .05); a.box((0, 4.55, 1.05), (3.9, .25, .35), P('chrome'), .05)
    return a

def lamp(P, lit=None):
    a = Acc(); K = P('black'); a.box((0, 0, .5), (.9, .9, 1.0), K, .08); a.box((0, 0, 5.5), (.34, .34, 10), K, .04); a.box((-1.4, 0, 10.4), (3.2, .34, .34), K, .04); a.box((-.6, 0, 9.7), (.22, .22, 1.7), K, .03, (0, .8, 0))
    a.box((-2.7, 0, 10.1), (.9, .7, .35), K, .05); a.box((-2.7, 0, 9.9), (.7, .55, .12), lit or mat('lampoff', '#d8d4c4', .4), .02); return a

def ring_wall(P, R=300, cy=60, H=86, hole=None):
    """a barreira: anel gigantesco de concreto e aco cercando a cidade"""
    a = Acc(); n = 72; c = mat('wallc', '#8d96a0', .45, stud=4) if not P.d else mat('wallcd', '#46545c', .5, stud=4); s = mat('walls'+str(P.d), '#4a5260' if not P.d else '#26303a', .4); r = mat('beacon', '#ff2a18', .4, emit=9)
    L = (2*R*math.sin(math.pi/n)+.6)/2; hz = mat('hazard'+str(P.d), '#ffc41f' if not P.d else '#8a6a1e', .4)
    for i in range(n):
        t = 2*math.pi*i/n; a.push((R*math.sin(t), cy+R*math.cos(t), 0), rz=-t, sc=2)
        a.box((0, 0, H/2), (L, 6, H), c, 0); a.box((0, 0, H+1), (L, 9, 2.4), s, 0); a.box((-L/2, -3.4, H/2), (2.6, 2.6, H), s, .2)
        for z in (14, 34, 54, 74): a.box((0, -3.2, z), (L, 1.0, 1.4), s, 0)
        a.box((0, -3.25, 3.2), (L, .5, 1.0), hz, 0)
        for x in (-6, 0, 6): a.box((x, -3.1, 24), (4.6, .5, 14), s, .1); a.box((x, -3.1, 64), (4.6, .5, 14), s, .1)
        if i % 2 == 0: a.box((-L/2, -4.6, H+3.2), (1.6, 1.6, 2.2), r, .2); a.box((-L/2, -4.9, 44), (.9, .5, 2.2), r, .1)
        a.pop()
    return a.obj('ring')

HS, LS, CS, SP, RW, FX, HX = 1.95, 1.65, 1.45, 32., 10., 16.4, 28.5      # escala das casas, postes e carros; passo entre casas; meia rua; cerca; frente das casas
def city(dead, far=True, detail=(-40, 152), extras=True, wall=True):
    """casas com 5x a altura do personagem (porta com 8, ele com 5.9)"""
    P = Pal(dead); rg = np.random.default_rng(7); a = Acc()
    a.box((0, 60, -.55), (660, 660, 1.0), P('grass'), 0); a.box((0, 60, -.02), (2*RW, 400, .08), P('road'), 0)
    for y in np.arange(-130, 250, 9): a.box((0, y, .035), (.6, 4.4, .02), P('line'), 0)
    for s in (-1, 1):
        a.box((s*(RW+.2), 60, .16), (.6, 400, .44), P('curb'), .05)
        for y in np.arange(detail[0]-24, detail[1]+40, 5.4): a.box((s*(RW+3.2), y, .10), (5.4, 5.25, .36), P('walk'), .05, (rg.uniform(-.02, .02), rg.uniform(-.03, .03), 0) if dead else (0, 0, 0))
    H = [house(P, k, 3+k).obj('house%d' % k) for k in range(5)]          # casas instanciadas: mesma ordem nas duas cidades
    for h in H: h.location = (0, 0, -100); h.hide_render = True
    def inst(o, loc, rz=0, sc=1):
        n = bpy.data.objects.new(o.name+'i', o.data); bpy.context.scene.collection.objects.link(n); n.location = loc; n.rotation_euler = (0, 0, rz); n.scale = (sc,)*3; return n
    order = [0, 1, 3, 2, 4, 0, 3, 1, 2, 4]; ys = np.arange(detail[0], detail[1], SP); O = lambda s: 0 if s > 0 else 9
    for i, y in enumerate(ys):
        inst(H[order[i % 10]], (HX, y, 0), -math.pi/2, HS); inst(H[order[(i+3) % 10]], (-HX, y+O(-1), 0), math.pi/2, HS)
    tree = Acc(); tree.cyl((0, 0, 0), (0, 0, 5), .55, P('wood'), .4, 10); L1, L2 = P('leaf'), P('leaf2')
    if not dead:
        for i in range(6): q = np.array([math.cos(i*1.05)*1.7, math.sin(i*1.05)*1.7, 6.2+(i % 3)*.9]); tree.blob(q, 2.0, L1 if i % 2 else L2, i, .06, 3)
        tree.blob((0, 0, 8.6), 2.2, L2, 9, .06, 3)
    else:
        for i in range(9):
            t = i*2.4; e = np.array([math.cos(t)*2.6, math.sin(t)*2.6, 6.5+i*.45]); b = np.array([0, 0, 3.6+i*.16]); tree.cyl(b, e, .2, P('wood'), .06, 6); tree.cyl(b+(e-b)*.6, e+np.array([math.sin(t)*1.2, math.cos(t), .9]), .09, P('wood'), .02, 5)
    T = tree.obj('tree'); T.hide_render = True
    for i, y in enumerate(ys):
        for s in (-1, 1): inst(T, (s*(25+rg.uniform(0, 3)), y+O(s)+SP/2+rg.uniform(-1, 1), 0), rg.uniform(0, 6), rg.uniform(1.5, 1.9))
    F = P('fence')
    for s in (-1, 1):
        for i, y in enumerate(np.arange(detail[0]-14, detail[1], 1.15)):
            yy = (y-detail[0]-O(s)) % SP; gate = min(yy, SP-yy) < 2.6
            if gate or (dead and rg.random() < .16): continue
            r = (0, 0, 0) if not dead else (rg.uniform(-.12, .12), rg.uniform(-.22, .22), 0); a.box((s*FX, y, 1.5), (.2, .66, 2.7), F, .0, r); a.gable((s*FX, y, 2.85), (.2, .66, .42), F, 0, 'x')
        for i, y0 in enumerate(ys):
            c = y0+O(s)
            for z in (.9, 2.1): a.box((s*(FX+.16), c+SP/2, z), (.14, SP-5.2, .22), F, 0)
            for q in range(5):
                if not dead: a.blob((s*rg.uniform(18, 18.8), c+7+q*4.4, 1.2), rg.uniform(1.4, 1.9), L1 if q % 2 else L2, q+i, .05, 3)
                elif q % 2: a.blob((s*18.4, c+7+q*4.4, .7), 1.2, L1, q+i, .3, 2)
            a.push((s*(FX-1.9), c-3.6, 0), rz=s*math.pi/2, sc=1.25); a.box((0, 0, 1.5), (.3, .3, 3), P('wood'), .02); a.box((0, 0, 3.3), (1.1, 1.7, 1.0), P('mail'), .18); a.box((.6, -.3, 3.7), (.08, .4, .5), P('red'), .02); a.pop()
            a.box((s*(FX+2.2), c, .05), (6.5, 3.6, .12), P('walk'), 0)
    LP = lamp(P).obj('lamp'); LP.hide_render = True; lamps = []
    for i, y in enumerate(np.arange(detail[0]+4, detail[1], 36)):
        for s in (-1, 1): lamps.append(inst(LP, (s*(RW+1.2), y+(0 if s > 0 else 18), 0), 0 if s > 0 else math.pi, LS)); lamps[-1].rotation_euler.y = rg.uniform(-.06, .06) if dead else 0
    cars = [car(P, c, v) for c, v in (('c1', 0), ('c2', 0), ('c3', 1), ('c4', 0))]; CO = [c.obj('car%d' % i) for i, c in enumerate(cars)]
    for c in CO: c.hide_render = True
    spots = [(6.2, 21, 0, 1), (-6.2, 38, math.pi, 0), (6.2, 66, 0, 2), (-6.2, 88, math.pi, 3), (6.2, 116, 0, 0), (-6.2, 140, math.pi, 1)]
    for i, (x, y, r, k) in enumerate(spots):
        n = inst(CO[k], (x, y, 0), r+(rg.uniform(-.5, .5) if dead else 0), CS)
        if dead: n.location.x *= rg.uniform(.6, 1); n.rotation_euler.x = rg.uniform(-.05, .05); n.rotation_euler.y = rg.uniform(-.06, .06); n.location.z = -.25
    if dead and extras:
        D = [P('conc'), P('wood'), P('roof'), P('trim')]
        for _ in range(420):
            x, y = rg.uniform(-15, 15), rg.uniform(detail[0], detail[1]); q = rg.uniform(.15, .75); a.box((x, y, q*.25), (q*rg.uniform(.6, 2.4), q, q*.5), D[rg.integers(4)], .02, (rg.uniform(-.4, .4), rg.uniform(-.4, .4), rg.uniform(0, 3)))
        for _ in range(26):                                             # rachaduras no asfalto
            x, y = rg.uniform(-8, 8), rg.uniform(detail[0], 100); t = rg.uniform(0, 3); k = mat('crack', '#0a1014', .9)
            for q in range(7): x2, y2 = x+math.cos(t)*1.7, y+math.sin(t)*1.7; a.box(((x+x2)/2, (y+y2)/2, .03), (1.85, rg.uniform(.08, .2), .02), k, 0, (0, 0, t)); x, y = x2, y2; t += rg.uniform(-.8, .8)
        for i in range(9): goo(a, rg.uniform(-10, 10), 6+i*9+rg.uniform(-3, 3), rg.uniform(.5, 1.4), GOO(), i, .05)
        for y in (30, 76): a.box((rg.uniform(-3, 3), y, .5), (.6, 22, .6), P('black'), .04, (0, 0, rg.uniform(.6, 1.2)))    # poste caido
        for s in (-1, 1):
            for y in range(int(detail[0]), int(detail[1]), 36): a.cyl((s*12, y, 18), (s*12+rg.uniform(-1, 1), y+18, 14.5), .07, P('black'), n=5); a.cyl((s*12, y+36, 18), (s*12, y+18, 14.5), .07, P('black'), n=5)
    a.obj('street')
    if far:
        k = 0
        for gx in (-206, -158, -98, 98, 158, 206):
            for gy in np.arange(-150, 235, 37):
                if (gx**2+(gy-60)**2) > 268**2: continue
                inst(H[k % 5], (gx, gy, 0), (0, math.pi/2, math.pi, -math.pi/2)[k % 4], HS); k += 1
                if k % 2: inst(T, (gx+20, gy+14, 0), k, 1.9)
        a2 = Acc(); [a2.box((gx, 60, -.01), (12, 400, .08), P('road'), 0) for gx in (-182, -130, 130, 182, -66, 66)]; a2.obj('ruas')
        tw = [tower(P, i, *s, i).obj('tw%d' % i) for i, s in enumerate([(16, 14, 48), (13, 13, 62), (18, 13, 38)])]
        for o in tw: o.hide_render = True
        for i, (x, y) in enumerate([(-58, 205), (-24, 238), (28, 216), (66, 202), (104, 232), (-100, 226), (0, 278), (-62, 266), (60, 268), (142, 206), (-146, 206)]): inst(tw[i % 3], (x, y, 0), (i % 2)*math.pi/2, 1.8+.2*(i % 3))
    if wall: ring_wall(P)
    return P, lamps, inst

def barrier_seg(y=0, w=60, h=60, hole=(3.0, 4.3), dead=False, face=-1):
    """trecho da barreira visto de perto, com o buraco escondido"""
    a = Acc(); c = mat('segc%d' % dead, '#8d96a0' if not dead else '#4e5c64', .45, stud=1); s = mat('segs%d' % dead, '#4a5260' if not dead else '#2a343e', .4); hw, hh = hole[0]/2, hole[1]
    a.box((-(w/2+hw)/2, y, h/2), (w/2-hw, 4, h), c, 0); a.box(((w/2+hw)/2, y, h/2), (w/2-hw, 4, h), c, 0); a.box((0, y, hh+(h-hh)/2), (hole[0], 4, h-hh), c, 0)
    f = y+face*2.05; rg = np.random.default_rng(2)
    for x in np.arange(-w/2, w/2+1, 7.5):
        if abs(x) > 2.4: a.box((x, f, h/2), (.9, .7, h), s, .08)
    for z in (9, 18, 30, 44): a.box((0, f, z), (w, .6, .8), s, .06)
    for i in range(26):                                                  # borda quebrada
        t = i/26*2*math.pi; x = math.cos(t)*(hw+.1); z = hh/2+math.sin(t)*(hh/2+.15)
        if z > .1: a.box((x, f+rg.uniform(-.1, .2), z), (rg.uniform(.4, .9), .6, rg.uniform(.4, .9)), c, .06, (rg.uniform(-.4, .4), rg.uniform(-.7, .7), rg.uniform(-.4, .4)))
    for i in range(7): x = rg.uniform(-1.5, 1.5); a.cyl((x, f-.1, hh+.2), (x+rg.uniform(-.3, .3), f+face*.5, hh-rg.uniform(.4, 1.1)), .05, s, n=6)
    return a.obj('seg')
