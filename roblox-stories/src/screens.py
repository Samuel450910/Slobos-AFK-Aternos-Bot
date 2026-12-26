"""telas da sala de monitoramento: atlas de cameras + mensagens"""
import os, sys, glob, numpy as np, cv2, skia
import sets as S
W = os.environ['RB_WORK']
def cctv(im, label, seed, sz=(480, 330), tint=(.80, 1.05, .92)):
    im = cv2.resize(im, sz, interpolation=cv2.INTER_AREA).astype(np.float32)/255; g = im.mean(-1, keepdims=True); im = (g+(im-g)*.35)*np.array(tint); im = np.clip(im*1.15, 0, 1); im[::3] *= .72; im += np.random.default_rng(seed).normal(size=im.shape[:2])[..., None]*.035
    im = (np.clip(im, 0, 1)*255).astype(np.uint8); cv2.putText(im, label, (14, 34), 0, .85, (235, 255, 240), 2, cv2.LINE_AA); cv2.putText(im, '03:%02d:%02d' % (seed*7 % 60, seed*13 % 60), (14, sz[1]-16), 0, .7, (235, 255, 240), 2, cv2.LINE_AA); cv2.circle(im, (sz[0]-26, 26), 9, (255, 40, 30), -1); return im
def crop(im, ar=480/330, cy=.5):
    h, w = im.shape[:2]; H = int(w/ar); y = int(np.clip(cy*h-H/2, 0, h-H)); return im[y:y+H]
def atlas(imgs, path):
    A = np.zeros((330*4, 480*4, 3), np.uint8)
    for k in range(16): im, l = imgs[k % len(imgs)]; A[(k//4)*330:(k//4+1)*330, (k % 4)*480:(k % 4+1)*480] = cctv(im if k < len(imgs) else im[:, ::-1], l if k < len(imgs) else 'CAM %02d' % (40+k), k+1)
    cv2.imwrite(path, A[..., ::-1])
def msg(path, l1, l2, l3, feed, flabel, dot, zone, col=(255, 46, 30)):
    w, h = 1680, 980; sf = skia.Surface(w, h); c = sf.getCanvas(); c.clear(skia.Color(9, 13, 18)); F = lambda s: S._tf(s); P = lambda *q, **k: skia.Paint(AntiAlias=True, Color=skia.Color(*q), **k); st = dict(Style=skia.Paint.kStroke_Style)
    for x in range(0, w, 60): c.drawLine(x, 0, x, h, P(40, 70, 90, 60))
    for y in range(0, h, 60): c.drawLine(0, y, w, y, P(40, 70, 90, 60))
    c.drawRect(skia.Rect.MakeWH(w, 96), P(*col)); c.drawString('⚠' if False else 'ALERTA', 34, 74, F(68), P(255, 255, 255)); t = 'CENTRAL DE CONTROLE'; f = F(48); c.drawString(t, w-34-f.measureText(t), 66, f, P(255, 255, 255))
    f = F(178); c.drawString(l1, (w-f.measureText(l1))/2, 278, f, P(*col))
    for i, l in enumerate((l2, l3)): f = F(124); c.drawString(l, (w-f.measureText(l))/2, 418+i*132, f, P(255, 255, 255))
    im = cctv(feed, flabel, 5, (560, 340)); c.drawImage(skia.Image.fromarray(np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]).copy(), skia.kRGBA_8888_ColorType), 60, 600); c.drawRect(skia.Rect.MakeXYWH(60, 600, 560, 340), P(*col, StrokeWidth=7, **st))
    c.drawRect(skia.Rect.MakeXYWH(680, 600, 940, 340), P(90, 170, 200, 255, StrokeWidth=4, **st)); c.save(); c.clipRect(skia.Rect.MakeXYWH(682, 602, 936, 336))
    for i, (x, r) in enumerate(((870, 120), (1180, 120))): c.drawCircle(x, 772, r, P(110, 190, 215, StrokeWidth=6, **st)); c.drawCircle(x, 772, r-14, P(60, 110, 130, StrokeWidth=3, **st)); [c.drawRect(skia.Rect.MakeXYWH(x-70+(q % 5)*30, 700+(q//5)*30, 18, 18), P(70, 130, 150)) for q in range(25)]
    c.drawRect(skia.Rect.MakeXYWH(1390, 700, 180, 144), P(110, 190, 215, StrokeWidth=6, **st)); c.drawLine(990, 772, 1060, 772, P(110, 190, 215, StrokeWidth=5, **st)); c.drawLine(1300, 772, 1390, 772, P(110, 190, 215, StrokeWidth=5, **st)); f = F(34)
    for x, l in ((870, 'CIDADE A'), (1180, 'CIDADE B'), (1480, 'CONTROLE')): c.drawString(l, x-f.measureText(l)/2, 642, f, P(190, 230, 240))
    for r, a in ((52, 70), (36, 130), (20, 255)): c.drawCircle(*dot, r, P(*col, a))
    f = F(40); c.drawString(zone, 700, 924, f, P(*col)); c.restore(); a = sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].copy(); a[::4] = (a[::4]*.8).astype(np.uint8); cv2.imwrite(path, a[..., ::-1])
if __name__ == '__main__':
    import post, re, tempo as TP
    LK = dict(re.findall(r"@shot\('(s\d+)', [\d.]+, [\d.]+, '(\w+)'", open(os.path.dirname(os.path.abspath(__file__))+'/shots.py').read()))
    def pr(n, f):
        """quadro na fracao f do plano; na previa, o mais proximo que existir"""
        f = f*(TP.TL[n][3]-TP.TL[n][2])
        fs = sorted(glob.glob(f'{W}/{sys.argv[1]}/{n}/*.exr')); p = min(fs, key=lambda q: abs(int(os.path.basename(q)[:4])-f)); return post.fx(*post.load(p), LK[n], out=None)
    # ele sempre foi observado: a cidade original, a passagem, a cidade abandonada e a propria fuga
    L = [('s03', 0.71, .60, 'CIDADE A'), ('s07', 0.96, .50, 'PASSAGEM'), ('s10', 0.30, .62, 'CIDADE B'), ('s01', 0.54, .52, 'CAM 01'), ('s16', 0.45, .45, 'CAM 07'), ('s09', 0.63, .45, 'CAM 10'), ('s05', 0.52, .52, 'CAM 04'), ('s22', 0.62, .58, 'CAM 16'),
         ('s04', 0.39, .60, 'BARREIRA'), ('s15', 0.58, .55, 'CAM 06'), ('s11', 0.57, .50, 'CAM 13'), ('s25', 0.43, .52, 'CAM 25'), ('s23', 0.51, .45, 'CAM 19'), ('s03', 0.29, .55, 'CAM 02'), ('s26', 0.32, .45, 'CAM 28'), ('s28', 0.44, .50, 'CAM 31')]
    atlas([(crop(pr(n, f), cy=c), l) for n, f, c, l in L], W+'/tex/atlas.png')
    dim = lambda x: (x.astype(np.float32)*.80).astype(np.uint8)
    msg(W+'/tex/msg204.png', 'EXPERIMENTO 204', 'PARTICIPANTE', 'FORA DA ÁREA.', dim(crop(pr('s02', .40), 560/340, .44)), 'CIDADE A', (1480, 772), 'SINAL FORA DA CIDADE A')
    msg(W+'/tex/msg001.png', 'EXPERIMENTO 001', 'LOCALIZAÇÃO', 'ATUALIZADA.', np.clip(crop(pr('s16', .50), 560/340, .42).astype(np.float32)*1.6, 0, 255).astype(np.uint8), 'CAM 07 - VAZIA', (1480, 772), 'NOVA POSIÇÃO: CONTROLE')
