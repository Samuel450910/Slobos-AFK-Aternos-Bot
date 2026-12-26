"""Finalizacao: neblina por profundidade, brilho, cor, vinheta, grao -> PNG 1080x1920"""
import sys, os, glob, argparse, numpy as np, cv2, OpenEXR
W = os.environ['RB_WORK']
#            neblina(cor linear, inicio, densidade, max)   exposicao bloom  sat  sombras        luzes          vinheta contraste
LOOK = dict(
 day  = dict(fog=((.42,.66,.90), 90, .0011, .42), ev=1.02, bloom=.10, sat=1.10, lo=(.000,.004,.012), hi=(1.03,1.0,.96), vig=.16, con=1.06),
 night= dict(fog=((.045,.085,.170), 6, .012, .7), ev=1.95, bloom=.34, sat=1.05, lo=(.002,.006,.018), hi=(1.03,1.0,.97), vig=.34, con=1.05),
 tun  = dict(fog=((.10,.17,.15), 3, .020, .6), ev=1.55, bloom=.36, sat=1.0, lo=(.002,.008,.010), hi=(1.0,1.02,.98), vig=.38, con=1.05),
 dead = dict(fog=((.215,.275,.245), 9, .0125, .90), ev=1.32, bloom=.30, sat=.86, lo=(.003,.009,.009), hi=(1.0,1.02,.97), vig=.36, con=1.10),
 deadair = dict(fog=((.215,.275,.245), 55, .0050, .80), ev=1.45, bloom=.30, sat=.9, lo=(.003,.009,.009), hi=(1.0,1.02,.97), vig=.36, con=1.14),
 deadtele = dict(fog=((.235,.295,.262), 12, .0085, .84), ev=1.35, bloom=.42, sat=.86, lo=(.003,.009,.009), hi=(1.0,1.02,.97), vig=.40, con=1.22),
 chase = dict(fog=((.235,.300,.265), 16, .0085, .88), ev=1.42, bloom=.34, sat=.92, lo=(.003,.008,.009), hi=(1.02,1.02,.96), vig=.38, con=1.14),
 gal  = dict(fog=((.115,.150,.128), 7, .014, .55), ev=1.42, bloom=.34, sat=.84, lo=(.002,.008,.006), hi=(.99,1.03,.97), vig=.40, con=1.10),
 corr = dict(fog=((.150,.040,.032), 9, .016, .72), ev=1.35, bloom=.36, sat=1.05, lo=(.008,.003,.006), hi=(1.03,.99,.98), vig=.40, con=1.08),
 mon  = dict(fog=((.030,.052,.075), 12, .010, .45), ev=1.35, bloom=.30, sat=1.02, lo=(.002,.005,.012), hi=(.98,1.0,1.04), vig=.36, con=1.08))
def load(p):
    with OpenEXR.File(p) as e: ch = {k: np.array(v.pixels) for q in e.parts for k, v in q.channels.items()}
    c = next(v for k, v in ch.items() if 'Combined' in k); z = next(v for k, v in ch.items() if 'Mist' in k)
    return np.nan_to_num(c[..., :3].astype(np.float32)), z.astype(np.float32)*400
def fx(c, z, look, seed=0, out=(1080, 1920), T=0):
    L = LOOK[look]; h, w = z.shape; col, st, dn, mx = L['fog']; yy = np.linspace(0, 1, h)[:, None]; r = np.random.default_rng(3)
    # neblina com "bancos" lentos + mais densa perto do chao
    nz = cv2.resize(r.random((7, 5)).astype(np.float32), (w*2, h), interpolation=cv2.INTER_CUBIC); o = int((T*.05 % 1)*w); nz = nz[:, o:o+w]
    zs = cv2.erode(z, np.ones((3, 3), np.uint8)); z = np.where(z > 395, zs, z)          # borda contra o ceu usa a profundidade do objeto (sem contorno claro)
    f = 1-np.exp(-np.maximum(0, z-st)*dn*(.75+.5*nz)); sky = z > 395; f = np.where(sky, np.minimum(f, mx*(.92 if look != 'day' else .10)), np.minimum(f, mx)); f = f*(.86+.14*yy if look != 'day' else 1)
    f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.0)                            # suaviza o serrilhado da mascara de neblina
    c = c*(1-f[..., None])+np.array(col, np.float32)*f[..., None]
    c = np.clip(c*L['ev'], 0, 40)
    b = np.maximum(0, c-.85); b = np.minimum(b, 8); g = np.zeros_like(c); 
    for s, k in ((w*.006, .5), (w*.020, .32), (w*.06, .18)):
        q = max(1, int(s/4)); sm = cv2.resize(b, (w//q, h//q), interpolation=cv2.INTER_AREA); g += k*cv2.resize(cv2.GaussianBlur(sm, (0, 0), s/q), (w, h), interpolation=cv2.INTER_LINEAR)
    c = c+g*L['bloom']*2.2
    x = c*.92; c = np.where(x < .62, x, .62+.38*(1-np.exp(-(x-.62)/.38)))                  # ombro suave nas altas luzes
    c = c*np.array(L['hi'], np.float32)+np.array(L['lo'], np.float32); c = np.clip(c, 0, 1); c = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055)
    lum = (c @ np.array([.2126, .7152, .0722], np.float32))[..., None]; c = lum+(c-lum)*L['sat']; c = np.clip(c, 0, 1); p = .42; c = np.where(c < p, p*(np.maximum(c, 0)/p)**L['con'], 1-(1-p)*((1-c)/(1-p))**L['con'])
    if out: c = cv2.resize(c.astype(np.float32), out, interpolation=cv2.INTER_LANCZOS4); bl = cv2.GaussianBlur(c, (0, 0), 1.6); c = c+(c-bl)*.45; h, w = out[1], out[0]
    X, Y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h)); v = 1-L['vig']*np.clip((X*X*.7+Y*Y*.75)-.25, 0, 2); c = c*v[..., None]
    gr = np.random.default_rng(seed).normal(size=(h//2, w//2)).astype(np.float32); gr = cv2.resize(gr, (w, h), interpolation=cv2.INTER_LINEAR); c = c+gr[..., None]*(.008 if look == 'day' else .011)
    return (np.clip(c, 0, 1)*255+.5).astype(np.uint8)
