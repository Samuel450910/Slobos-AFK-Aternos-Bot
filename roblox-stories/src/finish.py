"""Finalizacao: tratamento de imagem + transicoes + legendas palavra a palavra. finish.py PLANO... -> $RB_WORK/fin/PLANO.mkv ; finish.py --still 12.3 saida.png"""
import os, sys, json, math, re, subprocess, numpy as np, cv2, skia, post
W = os.environ['RB_WORK']; FPS = 24; OW, OH = 1080, 1920; HERE = os.path.dirname(os.path.abspath(__file__))
import tempo as TP
SH = {m[0]: dict(f0=TP.TL[m[0]][2], f1=TP.TL[m[0]][3], look=m[1]) for m in re.findall(r"@shot\('(s\d+)', [\d.]+, [\d.]+, '(\w+)'", open(HERE+'/shots.py').read())}
F_END, F_TOT = TP.F_END, TP.F_TOT; BEAT = 2*TP.Q; S0 = lambda n: TP.TL[n][2]/24; S1 = lambda n: TP.TL[n][3]/24
# ---------- transicoes: plano (ou plano+segundos no tempo velho), tipo, forca, quadros antes, quadros depois ----------
CUTS = [('s02', 'zoom', .7, 2, 3), ('s03', 'zoom', 1., 2, 4), ('s04', 'whipy', 1., 2, 3), ('s05', 'whip', 1., 3, 3), ('s06', 'zoom', .5, 1, 3), ('s07', 'punch', .5, 0, 4), ('s08', 'glow', 1., 4, 4), ('s09', 'glow', 1.3, 4, 5), ('s10', 'zoom', .9, 2, 3), ('s11', 'whip', -.8, 2, 3), ('s12', 'punch', .7, 0, 5), ('s13', 'punch', 1.0, 0, 5), ('s14', 'zoom', .6, 1, 2), ('s15', 'dip', 1., 3, 4),
        ('s16', 'whip', .6, 2, 2), ('s17', 'punch', .5, 0, 4), (40.4, 'punch', .8, 0, 5), ('s19', 'zoom', .5, 1, 3), ('s20', 'punch', 1.6, 0, 7), ('s21', 'whip', .6, 2, 2), ('s22', 'whip', 1., 2, 3), ('s23', 'whip', -1., 2, 3), ('s24', 'zoom', .9, 2, 2), (50.3, 'punch', .8, 0, 4), ('s25', 'zoom', .8, 1, 2), ('s26', 'glow', .8, 1, 3), ('s27', 'zoom', .9, 1, 2), ('s28', 'whip', .8, 1, 2), (54.72, 'punch', .8, 0, 4), (55.13, 'punch', 2.0, 0, 8),
        ('s30', 'dip', 1., 3, 4), (59.22, 'punch', .7, 0, 4), ('s31', 'glitch', 1., 2, 4), ('s32', 'glitch', 1.5, 3, 5), (64.3, 'glitch', .5, 0, 3), ('s33', 'zoom', .4, 1, 2), (69.86, 'punch', 1., 0, 5), (70.2, 'glitch', .8, 0, 8)]
CUTS = [((TP.TL[c][2] if isinstance(c, str) else round(TP.novo(c)*24)), *k) for c, *k in CUTS]
def onde(g): return next(n for n, s in SH.items() if s['f0'] <= g < s['f1'])
def warp(im, s=1., dx=0., dy=0., r=0.):
    h, w = im.shape[:2]; M = cv2.getRotationMatrix2D((w/2, h/2), r, s); M[0, 2] += dx; M[1, 2] += dy; return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def dirblur(im, n, vert=False):
    n = max(1, int(n)) | 1; return cv2.blur(cv2.blur(im, (1, n) if vert else (n, 1)), (1, max(1, n//2) | 1) if vert else (max(1, n//2) | 1, 1))
def zoomblur(im, k, n=9): return np.mean([warp(im, 1+k*i/(n-1)).astype(np.float32) for i in range(n)], 0).astype(np.uint8)
def trans(im, g):
    t = g
    for T, kind, amt, pre, posq in CUTS:
        d = t-T
        if not -pre <= d < posq: continue
        u = (1-(-d-1)/max(1, pre) if d < 0 else 1-d/max(1, posq)); u = max(0., min(1., u))**1.4; a = abs(amt)*u; sg = 1 if amt > 0 else -1; rg = np.random.default_rng(g)
        if kind == 'zoom': im = zoomblur(im, .16*a)
        elif kind == 'whip': im = dirblur(warp(im, 1.04, sg*(-1 if d < 0 else 1)*130*a), 150*a)
        elif kind == 'whipy': im = dirblur(warp(im, 1.04, 0, (1 if d < 0 else -1)*150*a), 170*a, True)
        elif kind == 'glow': f = im.astype(np.float32); b = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (OW//8, OH//8)), (0, 0), 9), (OW, OH)); im = np.clip(f*(1-.35*min(1, a))+b*.8*a+np.array([188, 214, 200], np.float32)*.62*a, 0, 255).astype(np.uint8)
        elif kind == 'dip': im = (im*(1-min(1, a*1.05))).astype(np.uint8)
        elif kind == 'punch': im = warp(im, 1+.075*a, 26*a*rg.normal(), 26*a*rg.normal(), 1.0*a*rg.normal()); im = np.clip(im.astype(np.float32)*(1+(.30*a if d < 2 else 0)), 0, 255).astype(np.uint8); im = rgbsplit(im, 9*a)
        elif kind == 'glitch':
            im = rgbsplit(im, 16*a); o = im.copy()
            for _ in range(int(3+9*a)): y = int(rg.integers(0, OH-60)); h = int(rg.integers(8, 130)); o[y:y+h] = np.roll(im[y:y+h], int(rg.normal()*150*a), 1)
            im = o
            if rg.random() < .5*a: im = np.clip(im.astype(np.float32)*1.35, 0, 255).astype(np.uint8)
    return im
def rgbsplit(im, d):
    d = int(round(d))
    if d < 1: return im
    o = im.copy(); o[..., 0] = np.roll(im[..., 0], d, 1); o[..., 2] = np.roll(im[..., 2], -d, 1); return o
# ---------- ritmo: batida na imagem, linhas de velocidade, pulso vermelho ----------
CITY = ('s01', 's02', 's03', 's04'); RUN = ('s20', 's21', 's22', 's23', 's24', 's25', 's26', 's27', 's28')
YY, XX = np.mgrid[0:OH, 0:OW].astype(np.float32); RAD = np.hypot((XX-OW/2)/(OW/2), (YY-OH*.46)/(OH*.5)); ANG = np.arctan2(YY-OH*.46, XX-OW/2)
def ritmo(im, g, n):
    T = g/24; ph = T % BEAT; a = .014 if n in CITY else .026 if n in RUN else 0
    if n == 's28' and T > TP.novo(55.1): a = 0
    if a: im = warp(im, 1+a*math.exp(-ph/.085))
    if a and n in RUN or n == 's35':
        rg = np.random.default_rng(g//2); k = 150; L = (rg.random(k) < .30)*rg.uniform(.4, 1, k); w = np.interp((ANG+math.pi)/(2*math.pi)*k, np.arange(k)+.5, L, period=k)
        f = np.clip((np.abs(((ANG+math.pi)/(2*math.pi)*k) % 1-.5)*-2+1), 0, 1); r0 = rg.uniform(.86, .98); m = (np.clip((RAD-r0)/.45, 0, 1)*w*f*(.62 if n != 's35' else .8))[..., None].astype(np.float32); im = (im*(1-m)+255*m).astype(np.uint8)
    if a and n in RUN: p = (.30+.34*math.exp(-ph/.14))*np.clip((RAD-.72)/.75, 0, 1)[..., None]; im = np.clip(im*(1-p)+np.array([255, 24, 16], np.float32)*p, 0, 255).astype(np.uint8)
    return im
# ---------- interface estilo jogo (desenhada aqui, sem marca nenhuma) ----------
UI = skia.Typeface.MakeFromFile(W+'/Montserrat-800.woff'); TRK = json.load(open(W+'/track.json')) if os.path.exists(W+'/track.json') else {}
def pop(t, d=.16): u = min(1, max(0, t/d)); return u*(1+.55*math.sin(math.pi*u)*(1-u)) if u < 1 else 1.
P_ = lambda c, **k: skia.Paint(AntiAlias=True, Color=skia.Color(*c), **k)
def txt(c, t, x, y, size, col=(255, 255, 255), w=0, tf=None, al=.5, a=255):
    f = skia.Font(tf or UI, size); f.setSubpixel(True); b = skia.TextBlob.MakeFromString(t, f); x -= f.measureText(t)*al
    if w: c.drawTextBlob(b, x, y, P_((10, 12, 18, a), Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=w, StrokeJoin=skia.Paint.kRound_Join))
    c.drawTextBlob(b, x, y, P_((*col, a)))
def rr(c, x, y, w, h, r, col, **k): c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, P_(col, **k))
def aviso(c, t, d, l1, l2, col, icone):
    """caixa que desce do topo, fica e sobe"""
    if not 0 <= t < d: return
    y = -260+430*pop(t, .20)-(0 if t < d-.14 else 430*((t-d+.14)/.14)**2); f = skia.Font(UI, 46); w = max(f.measureText(l2), skia.Font(UI, 30).measureText(l1))+190; x = (OW-w)/2
    rr(c, x, y+8, w, 136, 26, (0, 0, 0, 90)); rr(c, x, y, w, 136, 26, (22, 25, 34, 232)); rr(c, x, y, w, 136, 26, (*col, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=5); rr(c, x+20, y+22, 92, 92, 20, (*col, 255)); icone(c, x+66, y+68); txt(c, l1, x+134, y+52, 30, col, al=0); txt(c, l2, x+134, y+106, 46, al=0)
def ic_mapa(c, x, y): q = skia.Path(); q.addCircle(x, y-8, 24); q.moveTo(x-19, y+6); q.lineTo(x, y+34); q.lineTo(x+19, y+6); q.close(); c.drawPath(q, P_((255, 255, 255))); c.drawCircle(x, y-8, 10, P_((24, 120, 230)))
def ic_ok(c, x, y): q = skia.Path(); q.moveTo(x-24, y+2); q.lineTo(x-6, y+20); q.lineTo(x+26, y-18); c.drawPath(q, P_((255, 255, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=13, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))
def ic_olhos(c, x, y): [c.drawOval(skia.Rect.MakeXYWH(x+s*17-10, y-9, 20, 18), P_((255, 255, 255))) for s in (-1, 1)]
DIST = [('s20', 0, 14), ('s22', 0, 11), ('s23', 0, 9), ('s24', 0, 6), ('s25', 0, 8), ('s26', 0, 5), ('s27', 0, 4), ('s27', .85, 2), ('s28', .4, 1), ('s28', 1.0, 0)]
def interface(im, g, n):
    T = g/24; t = T-S0(n); sf = skia.Surface(OW, OH); c = sf.getCanvas(); c.clear(0); us = False
    if n in ('s01', 's02') and n in TRK:                                  # etiqueta com o nome, presa na cabeca
        x, y, h = TRK[n][g-SH[n]['f0']]; k = min(1.25, max(.42, h/330)); a = 1 if n == 's01' else max(0, 1-t/.25)
        if a > 0 and y > 40: us = True; txt(c, 'Decorar', x, y-22*k, 66*k, w=11*k, a=int(255*a))
    if n in ('s09', 's10'): us = True; aviso(c, T-S0('s09')-.30, 2.0, 'NOVA ÁREA DESCOBERTA', 'Cidade ???', (255, 190, 40), ic_mapa)
    if n == 's13' and n in TRK:
        x, y, h = TRK[n][g-SH[n]['f0']]; s = pop(t-.03, .12); us = True
        if s > 0: c.save(); c.translate(x, max(330, y-20)); c.scale(s, s); c.rotate(6*math.sin(t*50)*math.exp(-t*6)); txt(c, '!', 0, 0, 330, (255, 52, 36), 40, TFs); c.restore()
    if n in RUN and T < TP.novo(55.13):                                   # barra de distancia do monstro
        us = True; X = [S0(a)+(TP.novo(TP.TL[a][0]+b)-S0(a)) for a, b, _ in DIST]; m = float(np.interp(T, X, [q[2] for q in DIST])); u = pop(T-S0('s20'), .2); y = 150-300*(1-u); w = 700; x = (OW-w)/2; sh = 5*max(0, 1-m/7); x += sh*math.sin(g*2.3); y += sh*math.cos(g*3.1)
        rr(c, x-22, y-70, w+44, 150, 28, (22, 25, 34, 215)); rr(c, x-22, y-70, w+44, 150, 28, (255, 60, 44, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=5); txt(c, 'O INVERTIDO', x+8, y-20, 40, al=0); txt(c, f'{m:.0f} m', x+w-8, y-18, 48, (255, 84, 64) if m < 6 else (255, 210, 60), al=1); rr(c, x, y+8, w, 44, 22, (60, 64, 78, 255)); v = max(.06, min(1, 1-m/15)); rr(c, x, y+8, w*v, 44, 22, (255, 60, 44, 255)); rr(c, x+8, y+13, max(4, w*v-16), 12, 6, (255, 150, 130, 160))
    q = T-S0('s20')
    if 0 <= q < .95: us = True; s = pop(q, .12)*(1+.03*math.sin(g*2.5)); c.save(); c.translate(OW/2, 1010); c.scale(s, s); c.rotate(-4); txt(c, 'CORRA!', 0, 60, 250, (255, 52, 36), 38, TFs, a=int(255*min(1, (.95-q)/.12))); c.restore()
    if n == 's29': us = True; aviso(c, t-.30, 1.30, 'FUGA CONCLUÍDA', 'Você escapou!', (60, 205, 90), ic_ok)
    if not us: return im
    a = sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32); al = a[..., 3:]/255; return np.clip(im*(1-al)+a[..., :3]*al, 0, 255).astype(np.uint8)
# ---------- legendas ----------
TFs = skia.Typeface.MakeFromFile(W+'/LilitaOne-Regular.ttf'); FS = 98
def groups():
    ws = json.load(open(W+'/vo/words.json')); G = []; cur = []
    for i, w in enumerate(ws):
        cur.append(w); tx = ' '.join(x[2] for x in cur); nx = ws[i+1] if i+1 < len(ws) else None
        if nx is None or nx[3] != w[3] or nx[0]-w[1] > .30 or w[2][-1] in ',.!?' or len(tx)+1+len(nx[2]) > 21 or len(cur) >= 4: G.append(cur); cur = []
    LIG = {'o', 'a', 'do', 'da', 'de', 'em', 'um', 'uma', 'que', 'ao', 'para'}              # nao termina legenda em palavra de ligacao
    for x, y in zip(G, G[1:]):
        while len(x) > 1 and x[-1][2].lower() in LIG and y[0][3] == x[-1][3] and len(' '.join(w[2] for w in x[-1:]+y)) <= 27: y.insert(0, x.pop())
    # palavra curta sozinha no fim da frase volta para o grupo anterior
    out = []
    for g in G:
        if out and len(g) == 1 and len(g[0][2]) <= 10 and out[-1][-1][3] == g[0][3] and len(' '.join(x[2] for x in out[-1]+g)) <= 28 and out[-1][-1][2][-1] not in ',.!?': out[-1] += g
        else: out.append(g)
    return out
GR = groups(); HOT = {'NÃO', 'PERIGOSO', 'GIGANTESCA', 'PASSAGEM', 'ESCONDIDA', 'NINGUÉM', 'MARCAS', 'BAIXO', 'CORRENDO', 'TETO', 'PAREDE', 'CIMA', 'BARREIRA', 'MONSTRO', 'CABEÇA', 'IGUAL', 'CÂMERAS'}
def ylayout(g):
    f = skia.Font(TFs, FS); f.setSubpixel(True); lines = [[]]; mx = 910; sp = f.measureText(' ')*1.15+28
    for w in g:
        t = w[2].upper(); wd = f.measureText(t); L = lines[-1]
        if L and sum(x[1] for x in L)+sp*len(L)+wd > mx: lines.append([]); L = lines[-1]
        L.append((t, wd, w))
    return f, lines, sp
CY = dict(s04=1500, s16=420, s17=420, s18=420, s31=1500, s32=1500)            # altura da legenda por plano
def caption(im, T, n):
    k = next((i for i, g in enumerate(GR) if g[0][0]-.04 <= T < min(g[-1][1]+.38, GR[i+1][0][0]-.04 if i+1 < len(GR) else 99)), None)
    if k is None: return im
    g = GR[k]; f, lines, sp = ylayout(g); age = T-(g[0][0]-.04); u = min(1, age/.13); s = (.72+.36*u) if u < .8 else (1.008+.04*(1-u)/.2 if u < 1 else 1); s = max(.7, s)
    flip = 0
    if [w[2] for w in g][-1].startswith('baixo'): t0 = g[-1][0]; q = min(1, max(0, (T-t0)/.30)); flip = 180*(1-(1-q)**3)
    sf = skia.Surface(OW, 420); c = sf.getCanvas(); c.clear(0); lh = FS*1.06; cy = 210; c.translate(OW/2, cy); c.scale(s, s); c.rotate(flip); H = lh*len(lines)
    for pas in (0, 1, 2):
        for j, L in enumerate(lines):
            x = -(sum(a[1] for a in L)+sp*(len(L)-1))/2; y = -H/2+lh*j+FS*.80
            for t, wd, w in L:
                on = w[0]-.03 <= T; nx = next((q[0] for q in g if q[0] > w[0]), 99); act = on and T < min(w[1]+.06, nx-.03); core = re.sub(r'\W', '', t); hot = core in HOT; z = 1.09 if act else 1.; c.save(); c.translate(x+wd/2, y); c.scale(z, z); c.translate(-wd/2, 0); b = skia.TextBlob.MakeFromString(t, f)
                if pas == 0: c.drawTextBlob(b, 0, 9, skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 150), Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=20, StrokeJoin=skia.Paint.kRound_Join, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7)))
                elif pas == 1: c.drawTextBlob(b, 0, 0, skia.Paint(AntiAlias=True, Color=skia.Color(8, 8, 10), Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=19, StrokeJoin=skia.Paint.kRound_Join))
                else: col = ((255, 64, 48) if hot else (255, 224, 38)) if act else ((255, 96, 80) if hot and on else (255, 255, 255)); c.drawTextBlob(b, 0, 0, skia.Paint(AntiAlias=True, Color=skia.Color(*col)))
                c.restore(); x += wd+sp
    a = sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32); y0 = CY.get(onde(round((g[0][0]+.02)*24)), 1385)-cy
    al = a[..., 3:]/255*min(1, age/.05+.3); r = im[y0:y0+420].astype(np.float32); im = im.copy();
    im[y0:y0+420] = np.clip(r*(1-al)+a[..., :3]*al, 0, 255).astype(np.uint8); return im
def frame(g, src='exr', cap=True):
    if g >= F_END: return np.zeros((OH, OW, 3), np.uint8)                # corte seco para o preto, sem cartao final
    n = onde(g); s = SH[n]; p = f"{W}/{src}/{n}/{g-s['f0']+1:04d}.exr"
    if not os.path.exists(p) and src != 'exr': import glob; p = min(glob.glob(f'{W}/{src}/{n}/*.exr'), key=lambda q: abs(int(os.path.basename(q)[:4])-(g-s['f0']+1)))
    c, z = post.load(p); im = trans(ritmo(post.fx(c, z, s['look'], g, (OW, OH), g/24), g, n), g); return caption(interface(im, g, n), g/24, n) if cap else im
if __name__ == '__main__':
    if sys.argv[1] == '--still': cv2.imwrite(sys.argv[3], frame(round(float(sys.argv[2])*24), *sys.argv[4:5])[..., ::-1]); sys.exit()
    os.makedirs(W+'/fin', exist_ok=True); cv2.setNumThreads(1)
    for n in sys.argv[1:]:
        a, b = (F_END, F_TOT) if n == 'fim' else (SH[n]['f0'], SH[n]['f1']); out = f'{W}/fin/{n}.mkv'
        if os.path.exists(out): continue
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', '24', '-i', '-', '-c:v', 'libx264rgb', '-qp', '10', '-preset', 'ultrafast', '-threads', '1', out+'.tmp.mkv'], stdin=subprocess.PIPE)
        for g in range(a, b): p.stdin.write(frame(g).tobytes())
        p.stdin.close(); assert p.wait() == 0; os.replace(out+'.tmp.mkv', out); print('FIN', n, b-a, flush=True)
