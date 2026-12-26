"""deixa claro o "ele" de "percebi que ele tinha chegado": na gravacao saiu "quel tinha". alonga o "e", o "l" e completa com um "i"
tirado de "percebi" (mesma voz, mesma frase). ele.py ENTRADA(sem extensao) SAIDA [alongar_e alongar_l alongar_i volume_i]"""
import sys, json, numpy as np, soundfile as sf, parselmouth as pm
from parselmouth.praat import call
src, dst = sys.argv[1:3]; KE, KL, KI, GI = [float(x) for x in (sys.argv[3:7] or (1.6, 1.1, 1.8, 2.2))]
a, r = sf.read(src+'.wav'); T0, T1 = 58.40, 60.60; E0, E1, L1, I0, I1 = 59.000, 59.042, 59.108, 58.846, 58.902
at = lambda t: int(round(t*r)); n = int(.010*r); w = np.sin(np.linspace(0, np.pi/2, n))**2
def join(x, y): return np.r_[x[:-n], x[-n:]*(1-w)+y[:n]*w, y[n:]]
rms = lambda x: np.sqrt((x**2).mean()); i = a[at(I0):at(I1)].copy(); i *= rms(a[at(59.06):at(59.10)])/rms(i)*GI
x = join(a[at(T0):at(L1)], i); ins = len(x)/r-(L1-T0); fim = len(x)/r; tail = a[at(L1+.004):at(T1)]; x = join(x, tail); gap = len(x)/r-(T1-T0)
s = pm.Sound(x, r); m = call(s, 'To Manipulation', .005, 75, 300); pt = call(m, 'Extract pitch tier'); f = lambda t: call(pt, 'Get value at time', t)
e0, e1, l1 = E0-T0, E1-T0, L1-T0; pa, pb = f(e0), f(fim+.075); call(pt, 'Remove points between', e0, fim+.02)
for k in range(9): q = k/8; call(pt, 'Add point', e0+q*(fim-e0), pa*(1-q)+pb*q+4*np.sin(np.pi*q))
call([pt, m], 'Replace pitch tier'); d = call('Create DurationTier', 'd', 0, len(x)/r); eps = .0005
for t, v in ((e0-eps, 1), (e0, KE), (e1, KE), (e1+eps, KL), (l1, KL), (l1+eps, KI), (fim, KI), (fim+eps, 1)): call(d, 'Add point', t, v)
call([d, m], 'Replace duration tier'); y = call(m, 'Get resynthesis (overlap-add)').values[0]
# so o miolo passa pelo PSOLA; o resto continua sendo a gravacao original
D = len(y)/r-(T1-T0); c0, c1 = at(E0-.03)-at(T0), len(y)-(at(T1)-at(59.16)); z = join(join(a[at(T0):at(T0)+c0+n], y[c0:c1+n]), a[at(59.16)-0:at(T1)]); z = z[:]
out = np.r_[a[:at(T0)], z, a[at(T1):]]; D = (len(out)-len(a))/r; sf.write(dst+'.wav', out, r); dE = (KE-1)*(E1-E0)
W = json.load(open(src+'.json')); P = json.load(open(src+'.pho.json')); mv = lambda t: t if t <= E0 else (E0+(t-E0)*KE if t < E1 else (t+dE if t < L1 else t+D))
W = [[round(mv(p), 3), round(mv(q), 3), t] for p, q, t in W]; k = [i for i, v in enumerate(W) if v[2] == 'ele' and v[0] > 58][0]; W[k][0] = W[k-1][1] = E0+.02; W[k][1] = W[k+1][0] = round(L1+D, 3)
json.dump(W, open(dst+'.json', 'w'), ensure_ascii=False); json.dump([[round(mv(t), 3), k] for t, k in P], open(dst+'.pho.json', 'w'), ensure_ascii=False); print('acrescimo', round(D, 3), 'f0', round(pa), round(pb), W[k-1:k+2])
