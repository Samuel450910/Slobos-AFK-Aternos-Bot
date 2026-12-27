"""Trilha original no clima das Backrooms: synth caseiro e quentinho de fita velha na cidade, a mesma musica tocando longe, desafinada e abafada nos lugares vazios,
distorcida na perseguicao. Composicao propria (acordes, baixo e melodia escritos aqui). Grade: 1 passo = Q = semicolcheia (96 bpm em 1,5x; 128 bpm em 2x)."""
import numpy as np, scipy.signal as ss
from synth import *
AC = [((58, 62, 65, 69), 34), ((57, 60, 64, 67), 33), ((55, 58, 62, 65), 31), ((55, 60, 62, 64), 36)]        # Bb7M  Am7  Gm7  C9
MEL = [(0, 77, 2), (3, 74, 1), (4, 76, 2), (6, 72, 2), (8, 69, 3), (12, 72, 1), (13, 74, 3), (16, 74, 2), (19, 70, 1), (20, 72, 2), (22, 69, 2), (24, 67, 4), (29, 69, 1), (30, 72, 2)]    # (passo, nota, duracao) em 2 compassos
def tecla(m, d, v=1, seed=0, bri=1.):
    """teclado de brinquedo: seno + triangulo, coro lento, ataque macio"""
    n = N(d+.35); t = np.arange(n)/SR; f = mid(m); o = []
    for k in (0, 1):
        w = 1+.0035*np.sin(2*np.pi*(.9+.35*k)*t+seed*1.7+k*2); x = sine(f*w*(1+.0022*(-1)**k), n)+.32*bri*sine(2*f*w, n)*np.exp(-t/.35)+.14*bri*sine(3.003*f*w, n)*np.exp(-t/.14); o.append(x*np.minimum(1, t/.012)*np.exp(-t/(.55+d))*np.clip((d+.33-t)/.3, 0, 1))
    return np.stack(o, 1)*v*.42
def fita(x, fundo=.0016, vel=.55, flut=.00022, desaf=0.):
    """velocidade instavel de fita: balanco lento + tremido; desaf em semitons (pode ser um vetor)"""
    n = len(x); t = np.arange(n)/SR; r = 2**(np.broadcast_to(desaf, n)/12); p = np.cumsum(r)+SR*(fundo*np.sin(2*np.pi*vel*t)+fundo*.6*np.sin(2*np.pi*vel*2.37*t+1)+flut*np.sin(2*np.pi*7.3*t)); p = np.clip(p-p[0], 0, n-1)
    return np.stack([np.interp(p, np.arange(n), x[:, k]) for k in (0, 1)], 1)
def longe(x, h, lo=320, hi=2300, seco=.35):
    """alto-falante de teto, no fim do corredor"""
    y = np.stack([filt(x[:, k], lo, hi) for k in (0, 1)], 1); y = np.tanh(y*2.2)/2.2; return y*seco+np.stack([ss.fftconvolve(y[:, k], h[:, k])[:len(y)] for k in (0, 1)], 1)*.55
def compor(L, Q, S0, novo, fim):
    B = {}
    def put(b, t, x, g=1.): x = st(x)*g; o = B.setdefault(b, np.zeros((L, 2))); i = max(0, N(t)); e = min(L, i+len(x)); o[i:e] += x[:e-i]
    q0 = lambda n: round(S0(n)/Q)
    def tema(b, a, z, pads=1., mel=1., baixo=1., oit=0, tr=0, ini=0):
        """acordes, baixo e melodia do passo a ate z"""
        for i in range(a, z):
            k = (i-ini) % 32; nt, r = AC[k//8]; d = min(8, z-i)*Q
            if k % 8 == 0 or i == a:
                d = min(8-k % 8, z-i)*Q
                if pads: [put(b, i*Q+.012*j, tecla(m+tr, d*.95, .5, i+j, .7), .30*pads) for j, m in enumerate(nt)]; put(b, i*Q, pad([m+tr for m in nt[:3]], d, .8, 1100, .03, .12, i), .30*pads)
            if baixo and k % 8 in (0, 3, 6): put(b, i*Q, fade(np.tanh(sine(np.full(N(Q*2.6), mid(r+tr)), N(Q*2.6))*1.5)*np.exp(-np.arange(N(Q*2.6))/SR/.35), .006, .03), (.42 if k % 8 == 0 else .30)*baixo)
            if mel: [put(b, i*Q, tecla(m+12*oit+tr, l*Q, 1, i, 1.2), .50*mel) for s, m, l in MEL if s == k]
    def bat(b, a, z, v=1., cheio=1, ini=0):
        for i in range(a, z):
            k = (i-ini) % 16
            if k in (0, 7, 10): put(b, i*Q, kick(1 if k == 0 else .75), .62*v)
            if k in (4, 12): put(b, i*Q, clap(.8, k), .42*v)
            if cheio and k % 2 == 0: put(b, i*Q, hat(.6 if k % 4 else .4, k == 14, i % 7), .20*v)
    # 1) cidade: musiquinha feliz de fita velha
    c5, c9, c12, c15 = q0('s05'), q0('s09'), q0('s12'), q0('s15'); tema('fita', 0, c5); bat('fita', 0, c5)
    # 2) beco: continua, mais abafada e com menos bateria
    tema('beco', c5, c9, 1, .55, 1, ini=0); bat('beco', c5, c9, .55, 0)
    # 3) cidade vazia: a mesma musica saindo de um alto-falante distante
    tema('pa', c9, c12+1, .9, 1., .5, ini=c9); put('dr', S0('s09'), pad([34, 41], S0('s15')-S0('s09'), .8, 260, .6, .3, 3), .42); put('dr', S0('s12'), pad([39, 40], S0('s15')-S0('s12'), .8, 420, .05, .2, 4), .42); put('dr', S0('s12'), braam(27, 1.4, .8, 900), .30)
    # 4) sala das marcas: so a melodia, lenta e desafinada
    e = q0('s17'); [put('pa', (c15+i*2)*Q, tecla(m, 2.2*Q, 1, i, .8), .62) for i, m in enumerate((77, 74, 76, 72, 69, 72, 74, 73, 72, 71)) if c15+i*2 < e]; put('dr', S0('s15'), pad([33, 34], S0('s17')-S0('s15'), 1, 300, .4, .02, 5), .55)
    # 5) depois do silencio: tensao subindo
    c = novo(40.4); z = S0('s20'); put('dr', c, pad([26, 33], z-c, 1, 280, .3, .04, 6), .60); put('dr', c, boom(1, 36, 1.4, 40, .6), .6); [put('dr', S0('s19'), ens(m, z-S0('s19')-.02, .7, 3000, .5, .02, trem=12, gl=2, seed=m), .16) for m in (69, 70, 76)]
    # 6) perseguicao: o tema vira corrida
    a, z = q0('s20'), novo(55.1); f = [0, 7, 12, 7, 15, 12, 7, 12]
    put('x', a*Q, boom(1, 38, 1.8, 9, 1), .9)
    for i in range(a, int(z/Q)):
        k = (i-a) % 32; nt, r = AC[k//8]; r = (34, 33, 31, 32)[k//8]
        if k % 4 == 0: put('x', i*Q, kick(1), .95)
        if k % (4 if Q > .17 else 8) == (2 if Q > .17 else 4): put('x', i*Q, clap(1, i % 5), .80)      # video mais lento: bateria em dobro na corrida
        put('x', i*Q, hat(.7 if i % 2 == 0 else .4, k % 4 == 2, i % 7), .26); put('x', i*Q, sub808(r, Q*.95, .9, 2.2), .40 if k % 4 else .25); put('x', i*Q, spic(r+24+f[k % 8], .8, .10, i), .34); put('x', (i+.5)*Q, spic(r+36+f[(k+3) % 8], .5, .08, i+200), .20)
        [put('xm', i*Q, np.tanh(tecla(m, l*Q*.8, 1, i, 2)*4)*.35, .55) for s, m, l in MEL if s == k]
    # 7) alivio: a musica feliz volta por um instante; na sala das cameras ela sai dos alto-falantes e vai derretendo
    c29, c30, c33, c35 = q0('s29'), q0('s30'), q0('s33'), q0('s35'); tema('beco', c29+1, c30, 1, .9, .7, ini=c29+1); tema('pa', c30, c35, .9, 1., .4, ini=c30)
    put('dr', S0('s30'), pad([34, 41], S0('s33')-S0('s30'), .8, 260, .5, .2, 7), .34); put('dr', S0('s31'), braam(34, 1.2, .8, 1100), .40); put('dr', S0('s32'), braam(33, 1.4, 1, 1600), .48); put('dr', S0('s32'), boom(1, 34, 1.6, 23, .6), .6)
    a, z = S0('s33'), S0('s35')-.03; put('dr', a, pad([26, 27], z-a, 1, 280, .5, .03, 8), .62); [put('dr', a+.1+i*.15, ens(m, z-a-.1-i*.15, .6, 3000, .7, .02, trem=9+i, gl=2, seed=60+i), .15) for i, m in enumerate((68, 69, 75))]
    y = novo(69.86); put('dr', y, riser(max(.2, fim-y), 1, 500, 7000, 57, 24), .7); put('dr', fim, boom(1.1, 32, 1.6, 31, 1), .9)
    # acabamento: fita, alto-falante distante e queda de afinacao
    h = ir(2.6, 11, 3600); t = np.arange(L)/SR; g = lambda b: B.get(b, np.zeros((L, 2))); lp = lambda x, f: np.stack([filt(x[:, k], 45, f) for k in (0, 1)], 1)
    cai = np.interp(t, [0, S0('s11'), S0('s12'), S0('s12')+.6, S0('s15'), S0('s17')], [0, -.25, -.4, -3, -.35, -.9]); fim_ = np.interp(t, [S0('s30'), S0('s31'), S0('s32'), S0('s33'), S0('s35')], [-.1, -.3, -.7, -1.1, -2.4])
    pa = g('pa'); des = np.where(t < S0('s18'), cai, fim_)
    def trecho(x, d):                                                    # desafina em blocos para nao acumular atraso
        o = np.zeros_like(x); m = N(.5); w = np.hanning(2*m)[:, None]; r = 2**(d/12)
        for i in range(-m, len(x), m):
            c = i+m; k = float(r[min(len(r)-1, max(0, c))]); p = c+(np.arange(2*m)-m)*k; a, b = max(0, -i), min(2*m, len(x)-i); o[i+a:i+b] += np.stack([np.interp(p[a:b], np.arange(len(x)), x[:, j]) for j in (0, 1)], 1)*w[a:b]
        return o
    pa = longe(fita(trecho(pa, des), .0026, .42, .0003), h); chi = np.stack([filt(noise(L, 90+k), 1500, 9000) for k in (0, 1)], 1)*.010*np.interp(t, [0, S0('s29')], [1, 1])[:, None]
    lim = np.tanh(fita(lp(g('fita'), 6500), .0014, .6)*1.3)/1.3; bec = fita(lp(g('beco'), 1500), .0018, .5)
    return dict(mus=lim*1.0+bec*1.15+chi+lp(g('x'), 15000)*.9+g('xm')*.6, musL=pa*1.5+g('dr'))
