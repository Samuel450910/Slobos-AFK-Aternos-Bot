"""Rosto parametrico do Decorar (estilo Man Face): expressoes + lip sync, desenhado por quadro."""
import skia, math
import numpy as np
S = 640
# neutro = rosto da referencia. x,y em 0..1 (y para baixo). by=altura sobrancelha, ba=angulo (+ = medo), eo=abertura dos olhos
BASE = dict(by=0., ba=0., eo=.088, pr=.036, px=0., py=0., wide=0., mw=.48, mo=0., mc=.05, sk=1., wob=0., mx=.0, my=0., ch=1., teeth=0., sweat=0.)
EXP = {
 'smirk':   {},
 'serious': dict(sk=.0, mc=-.12, mw=.26, ch=0, ba=-.05, by=.01),
 'curious': dict(sk=.3, mc=.03, mw=.22, ch=0, by=-.035, eo=.095, ba=.03, wide=.25),
 'worry':   dict(sk=0, mc=-.32, mw=.25, ch=0, by=-.03, ba=.2, eo=.105, pr=.030, wide=.45, wob=.25),
 'fear':    dict(sk=0, mc=-.45, mw=.30, ch=0, by=-.065, ba=.34, eo=.17, pr=.023, wide=1., mo=.075, wob=.8, teeth=.6, sweat=.7),
 'scream':  dict(sk=0, mc=-.35, mw=.31, ch=0, by=-.085, ba=.36, eo=.20, pr=.018, wide=1., mo=.24, wob=.35, teeth=1., sweat=1.),
 'relief':  dict(sk=0, mc=.12, mw=.24, ch=0, by=-.01, ba=.14, eo=.055, wide=.1, mo=.05, sweat=.8),
 'shock':   dict(sk=0, mc=-.1, mw=.13, ch=0, by=-.09, ba=.18, eo=.21, pr=.016, wide=1., mo=.13, wob=0, sweat=.6),
}
def exp(name): d = dict(BASE); d.update(EXP[name]); return d
def mix(a, b, t): return {k: a[k] + (b[k] - a[k]) * t for k in a}

def lerp(a, b, t): return a + (b - a)*t
def _stroke(c, pts, w, taper=(.4, .4), a=255):
    """traco de pincel com largura variavel"""
    pts = np.array(pts, float); n = 40
    if len(pts) == 3: t = np.linspace(0, 1, n)[:, None]; p = (1-t)**2*pts[0] + 2*(1-t)*t*pts[1] + t*t*pts[2]
    elif len(pts) == 4: t = np.linspace(0, 1, n)[:, None]; p = (1-t)**3*pts[0] + 3*(1-t)**2*t*pts[1] + 3*(1-t)*t*t*pts[2] + t**3*pts[3]
    else:
        k = np.linspace(0, len(pts)-1, n); p = np.stack([np.interp(k, range(len(pts)), pts[:, i]) for i in (0, 1)], 1)
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; q = np.stack([-d[:, 1], d[:, 0]], 1)
    s = np.linspace(0, 1, n); ww = w/2 * np.minimum(1, np.minimum(taper[0] + s*5, taper[1] + (1-s)*5))
    poly = np.vstack([p + q*ww[:, None], (p - q*ww[:, None])[::-1]])
    path = skia.Path(); path.addPoly([skia.Point(*(x*S)) for x in poly], True)
    c.drawPath(path, skia.Paint(AntiAlias=True, Color=skia.Color(8, 8, 10, int(a))))

def _poly(c, pts, col, stroke=0):
    path = skia.Path(); path.addPoly([skia.Point(float(x)*S, float(y)*S) for x, y in pts], True)
    c.drawPath(path, skia.Paint(AntiAlias=True, Color=col, Style=skia.Paint.kStroke_Style if stroke else skia.Paint.kFill_Style,
                                StrokeWidth=stroke*S, StrokeJoin=skia.Paint.kRound_Join))

def draw(p, blink=0., path=None):
    sf = skia.Surface(S, S); c = sf.getCanvas(); c.clear(skia.Color(226, 226, 229, 255))
    K = skia.Color(8, 8, 10, 255); cy = .43
    for sd in (-1, 1):
        cx = .5 + sd*.232; wd = p['wide']; eo = p['eo']*(1-blink)
        hw = .098 + .008*wd                                  # meia largura do olho
        # contorno: vai do olho anguloso da referencia (wide=0) ao arregalado (wide=1)
        t = np.linspace(0, math.pi, 24); w2 = min(1, wd)
        rt = np.interp(np.linspace(0, 1, 24), [0, .3, .82, 1], [0, 1, 2, 3])
        rx = np.interp(rt, [0, 1, 2, 3], [-1, -.45, .72, 1.]); ry = np.interp(rt, [0, 1, 2, 3], [.30, -.62, -.66, .36])
        ex, ey = -np.cos(t), -.62*np.sin(t)
        top = [(cx + (lerp(a, b, w2))*hw*-sd, cy + lerp(c_, d_, w2)*eo) for a, b, c_, d_ in zip(rx, ex, ry, ey)]
        lx = np.linspace(1, -1, 24); ly = .36 + .06*np.sin(np.linspace(0, math.pi, 24)); ex, ey = np.cos(t), .5*np.sin(t)
        ly[-1] = .30
        bot = [(cx + lerp(a, b, w2)*hw*-sd, cy + lerp(c_, d_, w2)*eo) for a, b, c_, d_ in zip(lx, ex, ly, ey)]
        if eo > .012:
            _poly(c, top+bot, skia.Color(252, 252, 253, 255))
            c.save(); cp = skia.Path(); cp.addPoly([skia.Point(x*S, y*S) for x, y in top+bot], True); c.clipPath(cp, True)
            ix, iy = cx + p['px']*.05 + sd*-.004, cy - eo*.06 + p['py']*.045
            c.drawCircle(ix*S, iy*S, p['pr']*S, skia.Paint(AntiAlias=True, Color=K))
            c.drawCircle((ix+.011)*S, (iy-.012)*S, p['pr']*.28*S, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
            c.restore()
        _poly(c, top+bot, K, .010 + .005*wd); _stroke(c, top, .021, (.35, .35))
        if wd < .8:                                          # palpebra e canto interno da referencia
            _stroke(c, [(cx-.05, cy-eo*.62-.026), (cx, cy-eo*.62-.034), (cx+.055, cy-eo*.62-.026)], .006, a=230*(1-wd/.8))
            _stroke(c, [(cx-sd*.13, cy-.032), (cx-sd*.15, cy), (cx-sd*.13, cy+.028)], .010, a=255*(1-wd/.8))
        # sobrancelha grossa: angulo + levanta a ponta interna (medo)
        by = .325 + p['by'] - max(0, eo-.09)*.35; ba = p['ba']
        inn = (cx - sd*.098, by - ba*.12 + .004); mid = (cx + sd*.03, by - .028 - ba*.01); out = (cx + sd*.128, by + .042 + ba*.05)
        _stroke(c, [inn, mid, out], .036, (.75, .25))
        if wd < .5: _stroke(c, [(cx+sd*.102, by-.012), (cx+sd*.132, by+.016)], .007, a=200*(1-wd*2))
    # boca
    mx, my = .5 + p['mx'] - .0*p['sk'], .765 + p['my']; w = p['mw']/2; n = 40
    u = np.linspace(-1, 1, n); cur = p['mc']*.16*(1-u*u)*-1
    line = my - (-cur) * 1.0
    line = my + p['mc']*.16*(1-u*u) - p['mc']*.08
    line = line - p['sk']*.075*np.clip((u-.2)/.8, 0, 1)**1.6          # sorriso de canto
    line = line + p['wob']*.012*np.sin(u*8.5+.6)
    x = mx + u*w
    if p['mo'] > .008:
        env = np.sqrt(np.clip(1-u**2, 0, 1)); up = line - env*p['mo']*.38; lo = line + env*p['mo']*.72
        pts = list(zip(x, up)) + list(zip(x[::-1], lo[::-1]))
        _poly(c, pts, skia.Color(14, 6, 8, 255)); c.save()
        cp = skia.Path(); cp.addPoly([skia.Point(a*S, b*S) for a, b in pts], True); c.clipPath(cp, True)
        if p['mo'] > .05:
            c.drawOval(skia.Rect.MakeXYWH((mx-w*.6)*S, (my+p['mo']*.38)*S, w*1.2*S, p['mo']*.7*S), skia.Paint(AntiAlias=True, Color=skia.Color(170, 62, 66, 255)))
        if p['teeth'] > 0 or p['mo'] > .03:
            th = .022 + .012*p['teeth']
            tp = list(zip(x, up-.02)) + list(zip(x[::-1], (up+env*th)[::-1])); _poly(c, tp, skia.Color(246, 246, 244, 255))
        c.restore(); _poly(c, pts, K, .013)
    else:
        _stroke(c, list(zip(x, line)), .013, (.8, .5))
        if p['sk'] > .5: _stroke(c, [(x[0]+.002, line[0]-.018), (x[0], line[0]+.004), (x[0]+.006, line[0]+.022)], .010)
    if p['ch'] > .02: _stroke(c, [(.862, .575), (.828, .69), (.795, .81)], .009, a=255*p['ch'])
    if p['sweat'] > .02:
        for x0, y0, s in ((.835, .40, 1.), (.155, .52, .75)):
            q = skia.Path(); r = .017*s
            q.moveTo(x0*S, (y0-.045*s)*S); q.cubicTo((x0+r*1.4)*S, y0*S, (x0+r)*S, (y0+r*1.6)*S, x0*S, (y0+r*1.6)*S)
            q.cubicTo((x0-r)*S, (y0+r*1.6)*S, (x0-r*1.4)*S, y0*S, x0*S, (y0-.045*s)*S)
            c.drawPath(q, skia.Paint(AntiAlias=True, Color=skia.Color(120, 185, 235, int(210*p['sweat']))))
    im = sf.makeImageSnapshot()
    if path: im.save(path, skia.kPNG)
    return im

if __name__ == '__main__':
    import sys
    big = skia.Surface(S*4, S*2); c = big.getCanvas()
    for i, k in enumerate(EXP): c.drawImage(draw(exp(k)), (i % 4)*S, (i//4)*S)
    big.makeImageSnapshot().save(sys.argv[1], skia.kPNG)
