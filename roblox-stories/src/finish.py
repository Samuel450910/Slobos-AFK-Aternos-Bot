"""Finalizacao: tratamento de imagem + transicoes + legendas palavra a palavra. finish.py PLANO... -> $RB_WORK/fin/PLANO.mkv ; finish.py --still 12.3 saida.png"""
import os, sys, json, math, re, subprocess, numpy as np, cv2, skia, post
W = os.environ['RB_WORK']; FPS = 24; OW, OH = 1080, 1920; HERE = os.path.dirname(os.path.abspath(__file__))
SH = {m[0]: dict(f0=round(float(m[1])*24), f1=round(float(m[2])*24), look=m[3]) for m in re.findall(r"@shot\('(s\d+)', ([\d.]+), ([\d.]+), '(\w+)'", open(HERE+'/shots.py').read())}
F_END = round(70.5*24); F_TOT = round(72.8*24)
# ---------- transicoes: (instante do corte, tipo, forca, quadros antes, quadros depois) ----------
CUTS = [(3.1, 'zoom', .5, 2, 3), (4.6, 'zoom', 1., 3, 5), (8.1, 'whipy', 1., 3, 4), (10.9, 'whip', 1., 4, 4), (13.6, 'zoom', .35, 1, 3), (18.1, 'glow', 1., 6, 5), (20.2, 'glow', 1.2, 6, 7), (23.35, 'zoom', .8, 3, 4), (29.55, 'punch', .8, 0, 6), (30.35, 'zoom', .5, 1, 2), (31.2, 'dip', 1., 4, 5),
        (40.4, 'punch', .6, 0, 7), (43.65, 'punch', 1.4, 0, 8), (44.6, 'whip', .5, 2, 2), (45.4, 'whip', 1., 3, 3), (47.4, 'whip', -1., 3, 3), (49.35, 'zoom', .8, 2, 3), (50.3, 'punch', .7, 0, 5), (50.55, 'zoom', .7, 2, 2), (51.7, 'glow', .8, 2, 3), (53.25, 'zoom', .8, 2, 2), (54.15, 'whip', .7, 2, 2), (54.72, 'punch', .7, 0, 5), (55.13, 'punch', 1.8, 0, 9),
        (57.95, 'dip', 1., 4, 6), (59.22, 'punch', .5, 0, 5), (60.8, 'glitch', 1., 3, 5), (63.0, 'glitch', 1.5, 4, 7), (64.3, 'glitch', .5, 0, 3), (65.1, 'zoom', .3, 1, 2), (69.86, 'punch', .8, 0, 5), (70.2, 'glitch', .7, 0, 8)]
def warp(im, s=1., dx=0., dy=0., r=0.):
    h, w = im.shape[:2]; M = cv2.getRotationMatrix2D((w/2, h/2), r, s); M[0, 2] += dx; M[1, 2] += dy; return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def dirblur(im, n, vert=False):
    n = max(1, int(n)) | 1; return cv2.blur(cv2.blur(im, (1, n) if vert else (n, 1)), (1, max(1, n//2) | 1) if vert else (max(1, n//2) | 1, 1))
def zoomblur(im, k, n=9): return np.mean([warp(im, 1+k*i/(n-1)).astype(np.float32) for i in range(n)], 0).astype(np.uint8)
def trans(im, g):
    t = g
    for T, kind, amt, pre, posq in CUTS:
        c = round(T*24); d = t-c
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
GR = [h for g in groups() for h in ([g[:-1], g[-1:]] if g[-1][2] == 'perigoso.' else [g])]; HOT = {'PERIGOSO', 'PASSAGEM', 'NINGUÉM', 'MARCAS', 'BAIXO', 'CORRER', 'TETO', 'CIMA', 'BARREIRA', 'ELE', 'CABEÇA', 'IGUAL'}
def ylayout(g):
    f = skia.Font(TFs, FS); f.setSubpixel(True); lines = [[]]; mx = 910; sp = f.measureText(' ')*1.15+28
    for w in g:
        t = w[2].upper(); wd = f.measureText(t); L = lines[-1]
        if L and sum(x[1] for x in L)+sp*len(L)+wd > mx: lines.append([]); L = lines[-1]
        L.append((t, wd, w))
    return f, lines, sp
def caption(im, T):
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
    a = sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32); y0 = (400 if 36.1 < g[0][0] < 37.9 else 900 if 49.3 <= T < 50.55 else 540 if 8.1 < g[0][0] < 9.5 else 1385)-cy     # na revelacao do teto a legenda sobe para nao cobrir o rosto dele
    al = a[..., 3:]/255*min(1, age/.05+.3); r = im[y0:y0+420].astype(np.float32); im = im.copy();
    if 67.6 < T < 69.6: r *= 1-.80*np.clip(cv2.GaussianBlur(cv2.dilate(a[..., 3], np.ones((61, 91), np.uint8)), (0, 0), 22)/255, 0, 1)[..., None]     # o texto do monitor passa por tras da legenda
    im[y0:y0+420] = np.clip(r*(1-al)+a[..., :3]*al, 0, 255).astype(np.uint8); return im
def title(g):
    """preto + PARTE 2? ; dois olhos acendem, piscam e somem"""
    T = (g-F_END)/24; im = np.zeros((OH, OW, 3), np.uint8); sf = skia.Surface(OW, OH); c = sf.getCanvas(); c.clear(skia.Color(0, 0, 0)); rg = np.random.default_rng(g)
    if T > .42:
        u = min(1, (T-.42)/.16); s = 1.35-.35*(1-(1-u)**3)+.03*(T-.42); f = skia.Font(TFs, 214); t = 'PARTE 2?'; w = f.measureText(t); c.save(); c.translate(OW/2, 1010); c.scale(s, s); b = skia.TextBlob.MakeFromString(t, f)
        c.drawTextBlob(b, -w/2, 80, skia.Paint(AntiAlias=True, Color=skia.Color(255, 34, 22, int(150*u)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 34))); c.drawTextBlob(b, -w/2, 80, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, int(255*u)))); c.restore()
    e = min(1, max(0, (T-1.0)/.25))*(0 if 1.52 < T < 1.62 else 1)*(1 if T < 2.05 else 0)
    if e > 0:
        for sx in (-1, 1):
            for r, a in ((46, 40), (26, 90), (12, 255)): c.drawOval(skia.Rect.MakeXYWH(OW/2+sx*62-r, 640-r*.86, 2*r, 1.72*r), skia.Paint(AntiAlias=True, Color=skia.Color(240, 250, 255, int(a*e)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r*.35)))
    im = sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].copy()
    if .42 < T < .70 or 1.50 < T < 1.62:
        im = rgbsplit(im, 14*(1-(T-.42)/.28) if T < .8 else 8); o = im.copy()
        for _ in range(7): y = int(rg.integers(840, 1130)); h = int(rg.integers(6, 46)); o[y:y+h] = np.roll(im[y:y+h], int(rg.normal()*70), 1)
        im = o
    k = min(1, max(0, (72.8-70.5-T)/.12)); return (im*k).astype(np.uint8)
def frame(g, src='exr', cap=True):
    if g >= F_END: return title(g)
    n, s = next((n, s) for n, s in SH.items() if s['f0'] <= g < s['f1']); c, z = post.load(f"{W}/{src}/{n}/{g-s['f0']+1:04d}.exr"); im = trans(post.fx(c, z, s['look'], g, (OW, OH), g/24), g); return caption(im, g/24) if cap else im
if __name__ == '__main__':
    if sys.argv[1] == '--still': cv2.imwrite(sys.argv[3], frame(round(float(sys.argv[2])*24))[..., ::-1]); sys.exit()
    os.makedirs(W+'/fin', exist_ok=True); cv2.setNumThreads(1)
    for n in sys.argv[1:]:
        a, b = (F_END, F_TOT) if n == 'fim' else (SH[n]['f0'], SH[n]['f1']); out = f'{W}/fin/{n}.mkv'
        if os.path.exists(out): continue
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', '24', '-i', '-', '-c:v', 'libx264rgb', '-qp', '10', '-preset', 'ultrafast', '-threads', '1', out+'.tmp.mkv'], stdin=subprocess.PIPE)
        for g in range(a, b): p.stdin.write(frame(g).tobytes())
        p.stdin.close(); assert p.wait() == 0; os.replace(out+'.tmp.mkv', out); print('FIN', n, b-a, flush=True)
