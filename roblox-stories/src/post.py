"""Finalizacao: neblina por profundidade, brilho, cor, vinheta, grao -> PNG 1080x1920"""
import sys, os, glob, argparse, numpy as np, cv2, OpenEXR
W = os.environ['RB_WORK']
#            neblina(cor linear, inicio, densidade, max)   exposicao bloom  sat  sombras        luzes          vinheta contraste
LOOK = dict(
 day  = dict(fog=((.40,.72,1.0), 130, .0010, .40), ev=1.06, bloom=.05, sat=1.24, lo=(.000,.002,.006), hi=(1.02,1.0,.98), vig=.05, con=1.10),
 night= dict(fog=((.045,.085,.190), 8, .010, .6), ev=2.05, bloom=.24, sat=1.22, lo=(.002,.004,.014), hi=(1.03,1.0,.98), vig=.16, con=1.08),
 tun  = dict(fog=((.07,.15,.20), 4, .016, .5), ev=1.7, bloom=.26, sat=1.2, lo=(.002,.006,.010), hi=(1.0,1.02,1.0), vig=.20, con=1.08),
 dead = dict(fog=((.115,.215,.290), 16, .0068, .82), ev=1.55, bloom=.22, sat=1.20, lo=(.002,.004,.010), hi=(1.02,1.01,1.0), vig=.16, con=1.12),
 deadair = dict(fog=((.115,.215,.290), 90, .0022, .70), ev=2.0, bloom=.20, sat=1.2, lo=(.002,.004,.010), hi=(1.02,1.01,1.0), vig=.16, con=1.14),
 deadtele = dict(fog=((.130,.235,.315), 20, .0056, .80), ev=1.5, bloom=.34, sat=1.15, lo=(.002,.004,.010), hi=(1.0,1.02,1.0), vig=.20, con=1.18),
 chase = dict(fog=((.120,.220,.300), 24, .0056, .82), ev=1.6, bloom=.24, sat=1.22, lo=(.002,.004,.010), hi=(1.02,1.02,.99), vig=.20, con=1.14),
 gal  = dict(fog=((.085,.140,.190), 10, .009, .45), ev=1.65, bloom=.26, sat=1.15, lo=(.002,.006,.006), hi=(1.0,1.01,1.0), vig=.18, con=1.12),
 corr = dict(fog=((.170,.035,.035), 12, .012, .60), ev=1.5, bloom=.28, sat=1.22, lo=(.006,.002,.006), hi=(1.03,.99,.99), vig=.20, con=1.10),
 mon  = dict(fog=((.025,.060,.105), 14, .008, .38), ev=1.55, bloom=.26, sat=1.2, lo=(.002,.004,.012), hi=(.99,1.0,1.03), vig=.18, con=1.10))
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
    return (np.clip(c, 0, 1)*255+.5).astype(np.uint8)
