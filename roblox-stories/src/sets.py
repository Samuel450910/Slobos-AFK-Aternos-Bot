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
    ALIVE = dict(grass='#5da541', road='#4c5058', walk='#c3c4c2', curb='#dadad6', line='#f2edd8', trim='#f4f3ee', roof='#c9552e', blue='#4f8fd0', tan='#e0b277', green='#74b65a', pink='#e58f93', yel='#efcf63',
                 door='#2f6f63', wood='#7a4a2b', glass='#9ed0ee', leaf='#3f8f36', leaf2='#5aac3f', black='#1b1c20', fence='#f6f6f2', mail='#2f62b8', red='#d0342c', conc='#a9adb0', tire='#17171a', c1='#d8433a', c2='#3b7ddd', c3='#f0f0ee', c4='#f2b532', chrome='#b9bec4', brick='#a75b45', tow1='#8fb4cf', tow2='#d9cdb8', tow3='#b8c4c9')
    def __init__(s, dead): s.d = dead
    def __call__(s, n, **k):
        c = s.ALIVE[n]
        if s.d:
            q = np.array([int(c[i:i+2], 16) for i in (1, 3, 5)], float); g = q.mean(); q = (g+(q-g)*.34)*.60+np.array([4, 8, 6]); q[...] = np.clip(q, 0, 255)
            if n == 'glass': q = np.array([14, 18, 18.])
            if n in ('grass', 'leaf', 'leaf2'): q = np.array([66, 62, 42.])*(1 if n == 'grass' else .78)
            return mat('d_'+n, '#%02x%02x%02x' % tuple(int(x) for x in q), .72 if n != 'glass' else .12, grime=.85 if n not in ('glass', 'black', 'tire') else 0, bump=.25 if n in ('road', 'walk', 'grass', 'conc') else 0, **k)
        return mat('a_'+n, c, .16 if n == 'glass' else .55, grime=.12 if n in ('road', 'grass') else 0, gcol='#33402a' if n == 'grass' else '#2c2c30', bump=.15 if n in ('grass', 'road') else 0, **k)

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

def ring_wall(P, R=240, cy=40, H=86, hole=None):
    """a barreira: anel gigantesco de concreto e aco cercando a cidade"""
    a = Acc(); n = 72; c = mat('wallc', '#7d858c', .8, grime=.55, gcol='#3a3f45', bump=.2, scale=.12) if not P.d else mat('wallcd', '#3b423f', .85, grime=.8, scale=.12); s = mat('walls'+str(P.d), '#3e444c' if not P.d else '#22282a', .6, .3); r = mat('beacon', '#ff2a18', .4, emit=9)
    L = 2*R*math.sin(math.pi/n)+.6; hz = mat('hazard'+str(P.d), '#d9a21c' if not P.d else '#5c4a1e', .6)
    for i in range(n):
        t = 2*math.pi*i/n; a.push((R*math.sin(t), cy+R*math.cos(t), 0), rz=-t)
        a.box((0, 0, H/2), (L, 6, H), c, 0); a.box((0, 0, H+1), (L, 9, 2.4), s, 0); a.box((-L/2, -3.4, H/2), (2.6, 2.6, H), s, .2)
        for z in (14, 34, 54, 74): a.box((0, -3.2, z), (L, 1.0, 1.4), s, 0)
        a.box((0, -3.25, 3.2), (L, .5, 1.0), hz, 0)
        for x in (-6, 0, 6): a.box((x, -3.1, 24), (4.6, .5, 14), s, .1); a.box((x, -3.1, 64), (4.6, .5, 14), s, .1)
        if i % 2 == 0: a.box((-L/2, -4.6, H+3.2), (1.6, 1.6, 2.2), r, .2); a.box((-L/2, -4.9, 44), (.9, .5, 2.2), r, .1)
        a.pop()
    return a.obj('ring')

def city(dead, far=True, detail=(-40, 130), extras=True, wall=True):
    P = Pal(dead); rg = np.random.default_rng(7); a = Acc()
    a.box((0, 40, -.55), (520, 520, 1.0), P('grass'), 0); a.box((0, 45, -.02), (14, 330, .08), P('road'), 0)
    for y in np.arange(-110, 200, 7): a.box((0, y, .035), (.45, 3.4, .02), P('line'), 0)
    for s in (-1, 1):
        a.box((s*7.15, 45, .12), (.5, 330, .36), P('curb'), .05)
        for y in np.arange(detail[0]-20, detail[1]+30, 4.2): a.box((s*9.7, y, .08), (4.5, 4.1, .34), P('walk'), .04, (rg.uniform(-.02, .02), rg.uniform(-.03, .03), 0) if dead else (0, 0, 0))
    # casas instanciadas: mesma ordem nas duas cidades
    H = [house(P, k, 3+k).obj('house%d' % k) for k in range(5)]
    for h in H: h.location = (0, 0, -100); h.hide_render = True
    def inst(o, loc, rz=0, sc=1):
        n = bpy.data.objects.new(o.name+'i', o.data); bpy.context.scene.collection.objects.link(n); n.location = loc; n.rotation_euler = (0, 0, rz); n.scale = (sc,)*3; return n
    order = [0, 1, 2, 3, 4, 1, 0, 4, 2, 3]; ys = np.arange(detail[0], detail[1], 18.5)
    for i, y in enumerate(ys):
        inst(H[order[i % 10]], (18.5, y, 0), -math.pi/2); inst(H[order[(i+3) % 10]], (-18.5, y+4, 0), math.pi/2)
    tree = Acc(); tree.cyl((0, 0, 0), (0, 0, 5), .55, P('wood'), .4, 10); L1, L2 = P('leaf'), P('leaf2')
    if not dead:
        for i in range(6): q = np.array([math.cos(i*1.05)*1.7, math.sin(i*1.05)*1.7, 6.2+(i % 3)*.9]); tree.blob(q, 2.0, L1 if i % 2 else L2, i, .10, 3)
        tree.blob((0, 0, 8.6), 2.2, L2, 9, .1, 3)
    else:
        for i in range(9):
            t = i*2.4; e = np.array([math.cos(t)*2.6, math.sin(t)*2.6, 6.5+i*.45]); b = np.array([0, 0, 3.6+i*.16]); tree.cyl(b, e, .2, P('wood'), .06, 6); tree.cyl(b+(e-b)*.6, e+np.array([math.sin(t)*1.2, math.cos(t), .9]), .09, P('wood'), .02, 5)
    T = tree.obj('tree'); T.hide_render = True
    for i, y in enumerate(np.arange(detail[0]+9, detail[1], 18.5)):
        for s in (-1, 1): inst(T, (s*(21+rg.uniform(0, 3)), y+rg.uniform(-1, 1), 0), rg.uniform(0, 6), rg.uniform(.85, 1.15))
    F = P('fence')
    for s in (-1, 1):
        for i, y in enumerate(np.arange(detail[0]-9, detail[1], .82)):
            yy = (y-detail[0]) % 18.5; gate = abs(yy-(0 if s > 0 else 4)) < 1.7 or abs(yy-18.5-(0 if s > 0 else 4)) < 1.7
            if gate or (dead and rg.random() < .16): continue
            r = (0, 0, 0) if not dead else (rg.uniform(-.12, .12), rg.uniform(-.22, .22), 0); a.box((s*12.9, y, 1.15), (.14, .46, 2.0), F, .0, r); a.gable((s*12.9, y, 2.15), (.14, .46, .3), F, 0, 'x')
        for i, y0 in enumerate(ys):
            c = y0+(0 if s > 0 else 4)
            for z in (.7, 1.6): a.box((s*13.02, c+9.25, z), (.10, 15.2, .16), F, 0)
            for q in range(4):
                if not dead: a.blob((s*rg.uniform(14.2, 15), c+4.2+q*2.6, .9), rg.uniform(1.0, 1.4), L1 if q % 2 else L2, q+i, .07, 3)
                elif q % 2: a.blob((s*14.6, c+4.2+q*2.6, .5), .9, L1, q+i, .3, 2)
            a.push((s*11.6, c-2.6, 0), rz=s*math.pi/2); a.box((0, 0, 1.5), (.3, .3, 3), P('wood'), .02); a.box((0, 0, 3.3), (1.1, 1.7, 1.0), P('mail'), .18); a.box((.6, -.3, 3.7), (.08, .4, .5), P('red'), .02); a.pop()
            a.box((s*15.3, c, .04), (5.5, 2.2, .1), P('walk'), 0)
    LP = lamp(P).obj('lamp'); LP.hide_render = True; lamps = []
    for i, y in enumerate(np.arange(detail[0]+4, detail[1], 24)):
        for s in (-1, 1): lamps.append(inst(LP, (s*8.1, y+(0 if s > 0 else 12), 0), 0 if s > 0 else math.pi)); lamps[-1].rotation_euler.y = rg.uniform(-.06, .06) if dead else 0
    cars = [car(P, c, v) for c, v in (('c1', 0), ('c2', 0), ('c3', 1), ('c4', 0))]; CO = [c.obj('car%d' % i) for i, c in enumerate(cars)]
    for c in CO: c.hide_render = True
    spots = [(4.9, 16, 0, 1), (-4.9, 30, math.pi, 0), (4.9, 52, 0, 2), (-4.9, 66, math.pi, 3), (4.9, 88, 0, 0), (-4.9, 104, math.pi, 1)]
    for i, (x, y, r, k) in enumerate(spots):
        n = inst(CO[k], (x, y, 0), r+(rg.uniform(-.5, .5) if dead else 0))
        if dead: n.location.x *= rg.uniform(.6, 1); n.rotation_euler.x = rg.uniform(-.05, .05); n.rotation_euler.y = rg.uniform(-.06, .06); n.location.z = -.18
    if dead and extras:
        D = [P('conc'), P('wood'), P('roof'), P('trim')]
        for _ in range(520):
            x, y = rg.uniform(-12, 12), rg.uniform(detail[0], detail[1]); q = rg.uniform(.10, .55); a.box((x, y, q*.25), (q*rg.uniform(.6, 2.4), q, q*.5), D[rg.integers(4)], .02, (rg.uniform(-.4, .4), rg.uniform(-.4, .4), rg.uniform(0, 3)))
        for _ in range(26):                                             # rachaduras no asfalto
            x, y = rg.uniform(-6, 6), rg.uniform(detail[0], 90); t = rg.uniform(0, 3); k = mat('crack', '#080a09', .9)
            for q in range(7): x2, y2 = x+math.cos(t)*1.3, y+math.sin(t)*1.3; a.box(((x+x2)/2, (y+y2)/2, .03), (1.45, rg.uniform(.06, .16), .02), k, 0, (0, 0, t)); x, y = x2, y2; t += rg.uniform(-.8, .8)
        for i in range(9): goo(a, rg.uniform(-10, 10), 6+i*9+rg.uniform(-3, 3), rg.uniform(.5, 1.4), GOO(), i, .05)
        for y in (24, 61): a.box((rg.uniform(-3, 3), y, .5), (.4, 15, .4), P('black'), .04, (0, 0, rg.uniform(.6, 1.2)))    # poste caido
        for s in (-1, 1): 
            for y in range(int(detail[0]), int(detail[1]), 26): a.cyl((s*8.6, y, 11), (s*8.6+rg.uniform(-1, 1), y+13, 8.6), .05, P('black'), n=5); a.cyl((s*8.6, y+26, 11), (s*8.6, y+13, 8.6), .05, P('black'), n=5)
    a.obj('street')
    if far:
        k = 0
        for gx in (-190, -150, -110, -70, 70, 110, 150, 190):
            for gy in np.arange(-130, 175, 21):
                if (gx**2+(gy-40)**2) > 215**2: continue
                inst(H[k % 5], (gx, gy, 0), (0, math.pi/2, math.pi, -math.pi/2)[k % 4], 1.15); k += 1
                if k % 2: inst(T, (gx+11, gy+8, 0), k, 1.5)
        for gx in (-130, -90, 90, 130, -46, 46): a2 = Acc(); a2.box((gx, 40, -.01), (9, 330, .08), P('road'), 0); a2.obj('r%d' % gx)
        tw = [tower(P, i, *s, i).obj('tw%d' % i) for i, s in enumerate([(16, 14, 48), (13, 13, 62), (18, 13, 38)])]
        for o in tw: o.hide_render = True
        for i, (x, y) in enumerate([(-34, 150), (-14, 172), (16, 160), (38, 148), (62, 168), (-60, 164), (0, 196), (-38, 190), (36, 190), (84, 150), (-88, 150)]): inst(tw[i % 3], (x, y, 0), (i % 2)*math.pi/2, .9+.12*(i % 3))
    if wall: ring_wall(P)
    return P, lamps, inst

def barrier_seg(y=0, w=60, h=60, hole=(3.0, 4.3), dead=False, face=-1):
    """trecho da barreira visto de perto, com o buraco escondido"""
    a = Acc(); c = mat('segc%d' % dead, '#6d757b' if not dead else '#4a524e', .85, grime=.7, gcol='#23282b', bump=.35, scale=.4); s = mat('segs%d' % dead, '#363c43' if not dead else '#262d2c', .55, .4, grime=.4); hw, hh = hole[0]/2, hole[1]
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
