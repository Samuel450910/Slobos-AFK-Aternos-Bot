"""Instrumentos e efeitos sinteticos (tudo gerado por codigo: nenhuma amostra ou musica de terceiros). Sinais estereo (n,2) a 48 kHz."""
import numpy as np, scipy.signal as ss
SR = 48000
N = lambda d: int(round(d*SR))
def rng(s): return np.random.default_rng(s)
def noise(n, seed=0): return rng(seed).normal(size=n)*.35
def filt(x, lo=None, hi=None, o=2):
    if lo and hi: s = ss.butter(o, [lo, min(hi, SR*.49)], 'band', fs=SR, output='sos')
    elif lo: s = ss.butter(o, lo, 'high', fs=SR, output='sos')
    else: s = ss.butter(o, min(hi, SR*.49), 'low', fs=SR, output='sos')
    return ss.sosfilt(s, x, axis=0)
def res(x, f, q=8):
    b, a = ss.iirpeak(f, q, fs=SR); return ss.lfilter(b, a, x, axis=0)
def seg(n, *pts):
    """envelope por segmentos [(t 0..1, valor)]"""
    return np.interp(np.linspace(0, 1, n), [p[0] for p in pts], [p[1] for p in pts])
def fade(x, a=.004, r=.02):
    n = len(x); a, r = min(N(a), n//2), min(N(r), n//2); e = np.ones(n); e[:a] = np.linspace(0, 1, a); e[n-r:] = np.linspace(1, 0, r); return x*(e if x.ndim == 1 else e[:, None])
def st(x, pan=0.):
    """mono -> estereo com panorama -1..1 (escalar ou vetor)"""
    if x.ndim == 2: return x
    p = (np.clip(pan, -1, 1)+1)*np.pi/4; return np.stack([x*np.cos(p), x*np.sin(p)], 1)*1.19
def sweep(x, f0, f1, bw=.6, curve=1., blocks=60):
    """passa-banda com centro que varia (blocos com sobreposicao)"""
    n = len(x); y = np.zeros(n+1); h = max(256, n//blocks); w = np.hanning(2*h)
    for k in range(0, n, h):
        a = max(0, k-h-2048); s = x[a:min(n, k+h)]; c = f0*(f1/f0)**(min(1, k/n)**curve); g = filt(s, max(20, c*(1-bw/2)), c*(1+bw/2)); i0 = max(0, k-h); q = g[i0-a:]; ww = w[(i0-(k-h)):(i0-(k-h))+len(q)]; y[i0:i0+len(q)] += q*ww
    return y[:n]
def saw(f, n, ph=0.):
    """dente de serra sem aliasing (polyBLEP); f escalar ou vetor"""
    dt = np.broadcast_to(np.asarray(f, float)/SR, (n,)); p = (np.cumsum(dt)+ph) % 1; y = 2*p-1
    a = p < dt; t = p[a]/dt[a]; y[a] -= t+t-t*t-1; b = p > 1-dt; t = (p[b]-1)/dt[b]; y[b] -= t*t+t+t+1; return y
sine = lambda f, n, ph=0.: np.sin(2*np.pi*(np.cumsum(np.broadcast_to(np.asarray(f, float)/SR, (n,)))+ph))
mid = lambda m: 440*2**((m-69)/12)

# ---------- musica ----------
def ens(m, d, v=1, cut=2200, a=.25, r=.5, trem=0, gl=0, seed=0, vib=.10, sp=.8):
    """naipe de cordas: 7 serras desafinadas; trem=Hz de tremolo; gl=glissando em semitons"""
    n = N(d+r); R = rng(seed+int(m*7)); t = np.arange(n)/SR; out = np.zeros((n, 2)); g = gl*np.clip(t/d, 0, 1)**1.3
    for i in range(7):
        det = R.normal()*.075; f = mid(m+det+g+vib*np.sin(2*np.pi*(R.uniform(4.6, 5.8)*t+R.random()))); out += st(saw(f, n, R.random())*.16, (i/3-1)*sp)
    out = filt(filt(out, hi=cut), lo=max(30, mid(m)*.7)); e = np.minimum(1, t/a)*np.clip((d+r-t)/r, 0, 1)
    if trem: e = e*(.42+.58*np.abs(np.sin(np.pi*trem*t+.3*np.sin(2.1*t))))
    return out*e[:, None]*v
def spic(m, v=1, d=.13, seed=0):
    n = N(d+.10); t = np.arange(n)/SR; R = rng(seed); x = sum(saw(mid(m+R.normal()*.05), n, R.random()) for _ in range(4))*.25; x += filt(noise(n, seed), 1500, 6000)*.5*np.exp(-t/.012); x = filt(x, hi=1100+2600*v)*np.minimum(1, t/.004)*np.exp(-t/(d*.55)); return st(fade(x)*v, R.uniform(-.35, .35))
def box(m, v=1, wob=0, seed=0):
    """caixinha de musica"""
    n = N(2.2); t = np.arange(n)/SR; f = mid(m)*(1+wob*np.sin(2*np.pi*3.1*t+seed)); x = sine(f, n)*np.exp(-t/.7)+.28*sine(f*2.004, n)*np.exp(-t/.32)+.20*sine(f*6.27, n)*np.exp(-t/.07)+.10*sine(f*3.01, n)*np.exp(-t/.22); x[:N(.003)] *= np.linspace(0, 1, N(.003)); return st(fade(x, .001, .2)*v*.5, .35*np.sin(seed*2.4))
def piano(m, v=1, d=3.5):
    n = N(d); t = np.arange(n)/SR; f = mid(m); x = np.zeros(n)
    for k in range(1, 14):
        fk = f*k*np.sqrt(1+.0004*k*k)
        if fk < 9000: x += np.sin(2*np.pi*fk*t+k)*(1/k**1.15)*np.exp(-t*(.55+.32*k)*(f/140)**.4)
    x += filt(noise(n, int(m)), 200, 2200)*np.exp(-t/.02)*.25; return st(fade(x, .002, .4)*v*.4, (m-60)/40)
def pad(ms, d, v=1, cut=700, a=1.2, r=1.2, seed=0, vow=False):
    x = sum(ens(m, d, 1, 5000, a, r, seed=seed+i*11, vib=.05, sp=1) for i, m in enumerate(ms))/max(1, len(ms))**.6
    if vow: x = res(x, 620, 3)*.9+res(x, 1080, 4)*.6+res(x, 2600, 6)*.12
    return filt(x, hi=cut, o=2)*v
def braam(m=26, d=2.2, v=1, bright=1500):
    n = N(d); t = np.arange(n)/SR; x = np.zeros((n, 2)); R = rng(int(m))
    for i in range(10): x += st(saw(mid(m+(0, 0, 12, 12, 7, 0, 12, 19, 0, 24)[i]+R.normal()*.10), n, R.random())*(.3 if i < 6 else .16), (i % 5)/2-1)
    e = seg(n, (0, 0), (.02, 1), (.25, .8), (1, 0)); lo = filt(x, hi=260); hi = filt(np.tanh(x*2.2), 180, bright)*seg(n, (0, .2), (.06, 1), (.45, .35), (1, 0))[:, None]; sub = st(sine(mid(m), n)*.7); return np.tanh((lo*.8+hi*.7+sub)*1.2)*e[:, None]*v
def taiko(v=1, f=68, seed=0, d=.7):
    n = N(d); t = np.arange(n)/SR; x = sine(f*(1+1.6*np.exp(-t/.028)), n)*np.exp(-t/(d*.32)); x += filt(noise(n, seed), 160, 2400)*np.exp(-t/.022)*1.1*v; return st(np.tanh(fade(x, .001, .05)*1.6)*v, rng(seed).uniform(-.4, .4))
def boom(v=1, f=42, d=2.4, seed=0, hard=1.):
    n = N(d); t = np.arange(n)/SR; x = sine(f*(1+2.2*np.exp(-t/.05)), n)*np.exp(-t/(d*.30)); x += filt(noise(n, seed), hi=420)*np.exp(-t/(d*.16))*1.5; x += filt(noise(n, seed+1), 700, 6500)*np.exp(-t/.05)*.8*hard; return st(np.tanh(fade(x, .001, .3)*1.7)*v)
def riser(d, v=1, f0=180, f1=2600, m=38, up=24):
    n = N(d); t = np.arange(n)/SR; u = t/d; a = sweep(noise(n, 5), f0, f1, .7, 1.2)*2.4; b = sum(saw(mid(m+k+up*u**1.6+dt), n) for k, dt in ((0, 0), (0, .12), (7, .05), (1, -.06)))*.16; b = filt(b, hi=3200)*(.55+.45*np.sin(2*np.pi*np.cumsum((4+14*u*u)/SR))); e = u**2.3; return fade(st((a+b)*e*v, .5*np.sin(3*t)), .01, .012)
def revcym(d, v=1): n = N(d); u = np.linspace(0, 1, n); return fade(np.stack([filt(noise(n, 71+k), 2200, 11000) for k in (0, 1)], 1)*(u**3.4)[:, None]*v, .01, .015)
def heart(v=1):
    n = N(.75); t = np.arange(n)/SR; x = np.zeros(n)
    for t0, g in ((0, 1), (.27, .72)): q = np.maximum(0, t-t0); x += (t >= t0)*sine(52+46*np.exp(-q/.02), n)*np.exp(-q/.075)*np.minimum(1, q/.004)*g
    return st(filt(np.tanh(x*2), hi=240)*v)

# ---------- efeitos ----------
def whoosh(d=.5, v=1, lo=300, hi=2600, pk=.5, pan=(-.6, .6), seed=0):
    n = N(d); u = np.linspace(0, 1, n); a = sweep(noise(n, 20+seed), lo, hi, .9, .8, 40); b = sweep(noise(n, 40+seed), hi, lo, .9, .8, 40); e = np.where(u < pk, (u/pk)**2, ((1-u)/(1-pk))**1.6); x = (a*(1-u)+b*u)*e*2.6*v; return st(x, np.linspace(*pan, n))
def step(kind='conc', v=1, seed=0, run=0):
    R = rng(seed); n = N(.34); t = np.arange(n)/SR; x = sine((78+R.uniform(-8, 8))*(1+1.2*np.exp(-t/.012)), n)*np.exp(-t/(.035+.02*run))*.9
    k = dict(conc=(300, 2400, .022, .9), wet=(500, 5200, .040, .9), grass=(900, 6500, .060, .5), tile=(420, 3400, .018, .8), metal=(250, 2600, .016, .9))[kind]; q = R.uniform(.85, 1.15); x += filt(noise(n, seed+3), k[0]*q, k[1]*q)*np.exp(-t/k[2])*k[3]*2; t2 = np.maximum(0, t-.055/(1+run)); x += filt(noise(n, seed+9), k[0]*1.4, k[1]*1.3)*(t > .055/(1+run))*np.exp(-t2/.018)*.7
    if kind == 'metal': x += sum(np.sin(2*np.pi*f*q*t+i)*np.exp(-t/(.10-.012*i))*g for i, (f, g) in enumerate(((212, .5), (388, .34), (617, .25), (1130, .12))))
    if kind == 'wet': x += filt(noise(n, seed+5), 2500, 9000)*np.exp(-np.maximum(0, t-.02)/.07)*.8*(t > .02)
    if kind == 'tile': x += filt(noise(n, seed+6), 3000, 9000)*np.exp(-t/.09)*.18
    return fade(x, .001, .05)*v*.6
def claw(v=1, seed=0, metal=.5):
    """garra tocando teto/parede: varios estalos quase juntos + baque oco"""
    R = rng(seed); n = N(.26); t = np.arange(n)/SR; x = np.zeros(n)
    for _ in range(4): t0 = R.uniform(0, .035); q = np.maximum(0, t-t0); f = R.uniform(1500, 4600); x += (t >= t0)*(np.sin(2*np.pi*f*q)*np.exp(-q/.006)*.5+filt(noise(n, int(R.integers(1e6))), 1800, 9000)*np.exp(-q/.004)*1.3)
    x += sine(118*(1+.8*np.exp(-t/.01)), n)*np.exp(-t/.05)*.9+metal*sum(np.sin(2*np.pi*f*t)*np.exp(-t/.06)*.22 for f in (342*R.uniform(.9, 1.1), 731, 1240)); return fade(x, .0005, .05)*v*.55
def form(x, fs): return sum(res(x, f, q)*g for f, q, g in fs)
def growl(d=1.2, v=1, f0=44, seed=0, wet=.6, env=None):
    """ronco gutural com estalos"""
    n = N(d); R = rng(seed); t = np.arange(n)/SR; jit = np.interp(t, np.linspace(0, d, int(d*24)+2), R.normal(size=int(d*24)+2)); f = f0*(1+.22*jit); p = np.cumsum(f/SR) % 1; pul = np.exp(-p*9)-.1; src = pul+filt(noise(n, seed+1), 300, 5000)*pul*1.6*wet
    m = .5+.5*np.sin(2*np.pi*.9*t/d+seed); a = form(src, ((330, 5, 1.2), (780, 6, .9), (2350, 8, .55))); b = form(src, ((520, 5, 1.2), (1150, 6, .9), (2900, 8, .5))); x = np.tanh((a*(1-m)+b*m)*3.2)+.35*filt(src, hi=160); e = env if env is not None else seg(n, (0, 0), (.15, 1), (.7, .8), (1, 0)); return fade(x*np.resize(e, n), .01, .05)*v*.5
def rattle(d=1., v=1, r0=16, r1=30, seed=0):
    """estalos de garganta (chocalho)"""
    n = N(d); R = rng(seed); x = np.zeros(n); t = 0
    while t < d: x[min(n-1, N(t))] = R.uniform(.5, 1); t += 1/(r0+(r1-r0)*t/d)*R.uniform(.7, 1.3)
    x = ss.fftconvolve(x, np.exp(-np.arange(400)/60)*rng(seed+2).normal(size=400))[:n]; return fade(form(x, ((690, 7, 1), (1320, 9, .9), (2700, 10, .7)))*seg(n, (0, .2), (.2, 1), (.8, .9), (1, 0)), .005, .05)*v*1.6
def screech(d=.9, v=1, seed=0, base=620):
    """grito da criatura: camadas inarmonicas + ruido"""
    n = N(d); t = np.arange(n)/SR; u = t/d; R = rng(seed); wob = np.interp(t, np.linspace(0, d, int(d*40)+2), R.normal(size=int(d*40)+2)); f = base*(1+1.15*np.sin(np.pi*np.minimum(1, u*1.25))**.8+.05*wob+.10*np.sin(2*np.pi*71*t)); x = saw(f, n)+.8*saw(f*1.497, n)+.7*saw(f*.503, n)+.5*saw(f*2.03, n); x *= 1+.5*np.sin(2*np.pi*113*t); x += filt(noise(n, seed+4), 1800, 9000)*2.4; x = form(np.tanh(x*.8), ((1150, 3, 1), (2700, 4, 1.1), (4300, 5, .8)))+.25*np.tanh(x); x = np.tanh(x*1.6); y = growl(d, 1.5, 70, seed+8, 1.); return fade((x*.55+y)*seg(n, (0, 0), (.05, 1), (.75, .9), (1, 0)), .004, .04)*v*.7
def breath(d=.7, v=1, out=True, seed=0):
    n = N(d); x = noise(n, seed); a = form(x, ((560, 3, .9), (1250, 4, .8), (2500, 4, .55))) if out else form(x, ((900, 3, .5), (1900, 3, .9), (3400, 4, .7))); return fade(a*seg(n, (0, 0), (.3 if out else .6, 1), (1, 0))**1.4, .01, .05)*v*.9
def drip(v=1, f=900, seed=0): n = N(.22); t = np.arange(n)/SR; return fade(sine(f*(1+.9*np.minimum(1, t/.045)), n)*np.exp(-t/.030)+filt(noise(n, seed), 2500, 9000)*np.exp(-t/.005)*.5, .001, .05)*v*.5
def crack(v=1, seed=0):
    """estalo umido de osso"""
    R = rng(seed); n = N(.20); t = np.arange(n)/SR; x = np.zeros(n)
    for _ in range(R.integers(3, 7)): t0 = R.uniform(0, .09); q = np.maximum(0, t-t0); f = R.uniform(260, 1500); x += (t >= t0)*(np.sin(2*np.pi*f*q)*np.exp(-q/.008)+filt(noise(n, int(R.integers(1e6))), 500, 5200)*np.exp(-q/.006)*1.6)*R.uniform(.4, 1)
    return fade(np.tanh(x)+filt(noise(n, seed+7), 300, 1500)*np.exp(-t/.06)*.5, .0005, .05)*v*.6
def zap(d=.12, v=1, seed=0): n = N(d); t = np.arange(n)/SR; g = rng(seed).random(n//200+1).repeat(200)[:n] > .45; return fade((np.sign(np.sin(2*np.pi*120*t))*.3+filt(noise(n, seed), 2500, 12000)*1.6)*g*np.exp(-t/(d*.5)), .0005, .02)*v*.4
def slam(v=1, d=3.0, seed=0, big=1.):
    """porta de aco: modos metalicos + grave + ruido"""
    n = N(d); t = np.arange(n)/SR; R = rng(seed+99); x = boom(1.0*big, 38, d, seed, .8)[:, 0]
    for _ in range(34): f = np.exp(R.uniform(np.log(70), np.log(2600))); x += np.sin(2*np.pi*f*t+R.random()*6)*np.exp(-t/(R.uniform(.12, .75)*(300/f)**.35))*R.uniform(.05, .22)
    x += filt(noise(n, seed), 400, 7000)*np.exp(-t/.03)*1.8; return st(np.tanh(fade(x, .0005, .4)*1.4)*v)
def servo(d=.4, v=1, f0=90, f1=210, seed=0): n = N(d); u = np.linspace(0, 1, n); f = f0+(f1-f0)*np.sin(np.pi*u*.8); x = filt(saw(f, n)+.6*saw(f*2.51, n), hi=2200)*.5+filt(noise(n, seed), 600, 3800)*.9; return fade(x*seg(n, (0, .3), (.2, 1), (.9, .9), (1, 0)), .005, .02)*v*.5
def scrape(d=1.1, v=1, seed=0):
    """chapa de metal arrastando no concreto"""
    n = N(d); t = np.arange(n)/SR; R = rng(seed); r = np.interp(t, np.linspace(0, d, 24), R.uniform(16, 60, 24)); g = np.exp(-(np.cumsum(r/SR) % 1)*4); x = noise(n, seed)*g*2; y = form(x, ((310, 14, 1), (742, 18, 1.1), (1490, 22, .9), (2630, 24, .7), (4100, 20, .4)))+filt(x, 200, 5000)*.4; sq = sine(1180+240*np.sin(2*np.pi*1.7*t)+60*g, n)*.10*seg(n, (0, 0), (.4, 1), (.7, .2), (1, 0)); return fade(np.tanh((y+sq)*1.5)*seg(n, (0, .2), (.12, 1), (.85, .8), (1, 0)), .01, .06)*v*.6
def beep(fs, d=.12, gap=.06, v=1, rep=1, dirt=1.6):
    o = []
    for _ in range(rep):
        for f in fs: n = N(d); o += [fade(np.tanh((sine(f, n)+.35*sine(f*3, n)+.12*sine(f*5, n))*dirt), .003, .01)*.35, np.zeros(N(gap))]
    return np.concatenate(o)*v
def bird(seed=0, v=1):
    R = rng(seed); o = [np.zeros(1)]; f = R.uniform(2600, 4600)
    for _ in range(R.integers(2, 6)): d = R.uniform(.04, .11); n = N(d); u = np.linspace(0, 1, n); o += [sine(f*(1+R.uniform(-.25, .3)*u+.05*np.sin(2*np.pi*R.uniform(20, 45)*u*d)), n)*np.sin(np.pi*u)**.8, np.zeros(N(R.uniform(.02, .07)))]
    return st(np.concatenate(o)*v*.22, R.uniform(-.9, .9))
def wind(d, v=1, seed=0, f=(180, 620)):
    n = N(d); t = np.arange(n)/SR; o = []
    for k in (0, 1): x = noise(n, seed+k); a = filt(x, hi=240)*.9; m = .5+.5*np.sin(2*np.pi*.17*t+seed+k*.8)*np.sin(2*np.pi*.071*t+2); b = filt(x, f[0], f[1])*m*1.3+res(x, 410, 9)*m**2*.7+res(x, 660, 14)*(1-m)**2*.4; o.append(a+b)
    return np.stack(o, 1)*v*.6
def ir(d, seed=0, hi=6000, pre=.012, lo=120):
    n = N(d); t = np.arange(n)/SR; x = np.stack([rng(seed+k).normal(size=n) for k in (0, 1)], 1)*np.exp(-6.2*t/d)[:, None]; k = np.linspace(0, 1, n)[:, None]; x = filt(x, lo, hi)*(1-k)+filt(x, lo, hi*.35)*k; x = np.vstack([np.zeros((N(pre), 2)), x]); return x/np.sqrt((x**2).sum(0).mean())

# ---------- niveis previsiveis: efeito pontual pelo pico, ambiente pela media ----------
def _pk(f, k):
    def g(*a, **q): x = f(*a, **q); v = q.get('v', a[f.__code__.co_varnames.index('v')] if len(a) > f.__code__.co_varnames.index('v') else f.__defaults__[f.__code__.co_varnames.index('v')-(f.__code__.co_argcount-len(f.__defaults__))]); m = np.abs(x).max(); return x/m*k*abs(v) if m > 1e-9 else x
    return g
for _n, _k in dict(whoosh=.6, step=.75, claw=.75, growl=.7, rattle=.7, screech=.8, breath=.55, drip=.6, crack=.75, zap=.55, slam=.95, servo=.5, scrape=.6, beep=.55, bird=.4).items(): globals()[_n] = _pk(globals()[_n], _k)
_wind = wind
def wind(d, v=1, seed=0, f=(180, 620)): x = _wind(d, 1, seed, f); return x/np.sqrt((x**2).mean())*.13*v

# ---------- bateria e baixo (versao 2: trilha com batida) ----------
def kick(v=1, f=48, d=.32): n = N(d); t = np.arange(n)/SR; x = sine(f*(1+4.2*np.exp(-t/.018)), n)*np.exp(-t/(d*.42)); x += filt(noise(n, 3), 1800, 7000)*np.exp(-t/.004)*.7; return st(np.tanh(fade(x, .0005, .04)*2.0)*v*.8)
def clap(v=1, seed=0):
    n = N(.26); t = np.arange(n)/SR; e = sum(np.exp(-np.maximum(0, t-o)/.007)*(t >= o)*.6 for o in (0, .011, .023))+np.exp(-np.maximum(0, t-.03)/.065)*(t >= .03); x = np.stack([filt(noise(n, seed+k), 900, 7500) for k in (0, 50)], 1)*e[:, None]; return fade(np.tanh(x*1.8), .0005, .05)*v*.55
def hat(v=1, op=0, seed=0): n = N(.22 if op else .06); t = np.arange(n)/SR; return st(fade(filt(noise(n, seed), 7000, 15000)*np.exp(-t/(.07 if op else .014)), .0005, .01)*v*.8, .25*(-1)**seed)
def sub808(m, d, v=1, dist=1.6, gl=0): n = N(d); t = np.arange(n)/SR; x = sine(mid(m+gl*np.exp(-t/.04)), n)*np.minimum(1, t/.003)*np.exp(-t/(d*.8)); return st(fade(np.tanh(x*dist*1.6)*.75, .001, .03)*v)
def sino(m, v=1, d=.30, seed=0):
    """sino metalico curto (tipo cowbell afinado) para a melodia da fuga"""
    n = N(d); t = np.arange(n)/SR; f = mid(m); x = (np.sign(sine(f, n))*.5+np.sign(sine(f*1.482, n))*.38); x = filt(x, max(200, f*.8), 5200)*(np.exp(-t/.05)*.7+np.exp(-t/(d*.45))*.5); return st(fade(np.tanh(x*1.4), .001, .03)*v*.5, .2*np.sin(seed*1.7))
def pluck(m, v=1, d=.28, seed=0, cut=2600): n = N(d); t = np.arange(n)/SR; f = mid(m); x = saw(f*1.003, n)*.5+saw(f*.997, n, .3)*.5; x = filt(x, hi=cut)*.7+filt(x, hi=700)*.5; return st(fade(x*np.exp(-t/(d*.35))*np.minimum(1, t/.003), .001, .03)*v*.6, .4*np.sin(seed*2.1))
