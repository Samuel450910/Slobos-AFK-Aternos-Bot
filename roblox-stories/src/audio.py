"""Trilha original + efeitos + ambiente + narracao, no tempo exato dos planos (shots.py). Saida: $RB_WORK/vo/mix.wav e as faixas separadas."""
import os, sys, math, json, numpy as np, scipy.signal as ss, soundfile as sf
from synth import *
import tempo as TP
from tempo import TL, Q, novo, FPS
W = os.environ['RB_WORK']; T_END = TP.F_TOT/FPS; F_PRETO = TP.F_END/FPS; BUS = {}; L_ = N(T_END)+SR*6; MAPA = [False]
def put(b, t, x, g=1., pan=0.):
    if MAPA[0]: t = novo(t)                                         # efeitos sao escritos no tempo velho dos planos
    x = st(x, pan)*g; o = BUS.setdefault(b, np.zeros((L_, 2))); i = N(t); j = max(0, -i); i = max(0, i); e = min(L_, i+len(x)-j); o[i:e] += x[j:j+e-i]
def bed(b, a, z, fn, g=1., pan=0., fi=.2, fo=.25):
    """som continuo de a ate z (tempo velho), criado ja com a duracao nova"""
    d = novo(z)-novo(a); put(b, a, fade(fn(d), fi, fo), g, pan)
def cross(fn, d, off=0., per=1., dt=1/480):
    """instantes em que fn(t)/per+off cruza um inteiro"""
    t = np.arange(0, d, dt); v = np.floor(np.array([fn(q) for q in t])/per+off); return [float(t[i]) for i in np.nonzero(np.diff(v) != 0)[0]+1]
def steps(t0, d, ph, kind, v=.5, run=0, pan=0., bus='sfx', seed=0):
    for i, t in enumerate(cross(ph, d, .5, .5)): put(bus, t0+t, step(kind, 1, seed+i, run), v*(.88+.24*((i*7) % 5)/5), pan+(.08 if i % 2 else -.08))
def scuttle(t0, d, s, stride, v=.5, metal=.5, pan=(0, 0), bus='sfx', seed=0):
    for k, o in enumerate((0, .08, .5, .58)):
        for i, t in enumerate(cross(s, d, o, stride)): put(bus, t0+t, claw(1, seed+i*4+k, metal), v*(1 if k in (0, 2) else .7), pan[0]+(pan[1]-pan[0])*t/d+(.25 if k < 2 else -.25))

# ================= MUSICA (re menor, 128 bpm; tema proprio; os cortes caem na batida) =================
TEMA = [74, 81, 77, 76, 74, 69, 73, 74]; S0 = lambda n: TL[n][2]/FPS; S1 = lambda n: TL[n][3]/FPS
def grade(a, b, k=2):
    """instantes da grade (k divisoes por meia batida) entre a e b: (indice na semicolcheia, t)"""
    i = int(math.ceil(a/(Q/k)-.05))
    while i*Q/k < b-.02: yield i, i*Q/k; i += 1
def bateria(a, b, kk, cl, hh, v=1., bus='mus', off=0):
    """padroes de 16 semicolcheias (0..1)"""
    for i, t in grade(a, b):
        q = (i-off) % 16
        if kk[q]: put(bus, t, kick(kk[q]), .95*v)
        if cl[q]: put(bus, t, clap(cl[q], i % 5), .85*v)
        if hh[q]: put(bus, t, hat(hh[q], hh[q] == .9, i % 7), .34*v)
def musica():
    M = 'mus'; P = 'musL'; o = 0
    HAR = (38, 34, 31, 33)                                          # Dm Bb Gm A
    # --- cidade: gancho com batida desde o primeiro quadro
    a, b = 0, S1('s04'); put(M, 0, boom(1, 40, 2.0, 1, .8), .8); put(M, 0, braam(26, 1.4, .8, 1500), .32)
    bateria(0, b-Q*2, (1, 0, 0, 0, 0, 0, .8, 0, 1, 0, .6, 0, 0, 0, 0, 0), (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, .35), (.5, 0, .5, .3, .5, 0, .9, 0, .5, 0, .5, .3, .5, .3, .9, 0), .62)
    for i, t in grade(0, b, 1):
        r = HAR[(i//8) % 4]
        if i % 8 in (0, 3, 6): put(M, t, sub808(r, .36, .9), .50)
        put(P, t, box(TEMA[i % 8]+(0, -2, 0, -1)[(i//8) % 4]*(i % 8 in (1, 2)), .8, 0, i), .40); put(M, t, pluck(r+24+(0, 7, 12, 7, 3, 7, 12, 15)[i % 8], .8, .22, i), .34)
    c = S0('s03'); put(M, c-.9, revcym(.9, .9), .5); put(M, c, boom(1, 34, 2.6, 2, .7), .85); put(M, c, braam(34-12, 2.4, .9, 1300), .50); put(M, c, ens(62, 2.0, .6, 2600, .1, .4, trem=10), .22); put(M, S0('s04'), taiko(1, 48, 4, 1.2), .6); put(M, b-Q*4, riser(Q*4, .7, 200, 3000, 38, 12), .34)
    # --- beco: batida abafada, relogio
    a, b = S0('s05'), S1('s08'); put(M, a, boom(.9, 38, 2, 3, .4), .6); put(M, a, pad([38, 45, 53], b-a-.4, .8, 420, .4, .4, 6), .52)
    bateria(a, S0('s07')+Q*3, (1, 0, 0, 0, 0, 0, 0, .5, .8, 0, 0, 0, 0, 0, 0, 0), (0,)*16, (.4, 0, .25, 0, .4, 0, .25, 0, .4, 0, .25, 0, .4, .2, .25, .2), .52)
    for i, t in grade(a, b, 1):
        put(P, t, filt(st(claw(1, 5, .1)), 1800), .13*(1 if i % 2 else .7), .3 if i % 2 else -.3)
        if i % 2 == 0: put(P, t, pluck((50, 57, 56, 53)[i//2 % 4], .8, .4, i, 1500), .36)
        if i % 8 in (0, 5): put(M, t, sub808((38, 37, 34, 33)[(i//8) % 4], .5, .8), .40)
    c = S0('s07'); put(M, c, riser(1.0, .7, 200, 3000, 38, 12), .32); put(P, novo(17.2), pad([58, 65, 69, 76], 1.0, .8, 2600, .06, .8, 7, True), .55); put(M, novo(17.2), boom(.9, 44, 1.6, 5, .3), .6); [put(P, novo(17.2)+i*Q/2, box(m, .8, 0, i), .34) for i, m in enumerate((70, 74, 77, 81, 86))]; put(M, b-.9, revcym(.9, 1), .6)
    # --- cidade morta: meio tempo pesado, tema desafinado
    a, b = S0('s09'), S0('s12'); put(M, a, boom(1, 34, 2.8, 6, .6), .95); put(M, a, braam(26, 1.8, .9, 1000), .45); put(M, a, pad([38, 45, 53, 57], b-a, .8, 520, .2, .2, 8), .52)
    bateria(a, b-Q, (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, .7, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0), (.4, 0, .4, 0, .4, 0, .4, .3, .4, 0, .4, 0, .4, .3, .4, .3), .60, off=round(a/(Q/2)) % 16)
    for i, t in grade(a, b, 1):
        k = i-round(a/Q)
        if k % 8 in (0, 5): put(M, t, sub808((26, 26, 34, 33)[(k//8) % 4], .62, 1, 2.2), .48)
        put(P, t, box((TEMA[:7]+[70])[k % 8]-(12 if k % 3 == 2 else 0), .8, .012, k), .32)
    put(M, S0('s10'), boom(.9, 34, 2.2, 7, .4), .6); put(M, S0('s10'), ens(57, 1.3, .6, 2200, .1, .3, trem=9), .22)
    c = S0('s12'); put(M, c-.7, revcym(.7, 1), .5); put(M, c, braam(26, 1.5, 1, 1100), .62); [put(M, c+.05, ens(m, S0('s13')-c-.05, .6, 3800, .5, .05, trem=13, gl=1.5, seed=m), .24) for m in (80, 81, 84, 87)]
    put(M, S0('s13'), taiko(1, 48, 3, 1.2), .7); put(M, S0('s13'), heart(1), .9); put(M, S0('s14'), heart(1), .8)
    # --- galeria: tensao crescente que PARA de repente
    a, b = S0('s15'), S0('s17'); put(M, a, pad([26, 38], b-a, 1, 300, .5, .02, 10), .70); put(M, a, pad([39], b-a, .7, 340, 1.6, .02, 12), .36)
    for i, t in grade(a, b, 1):
        k = i-round(a/Q); u = (t-a)/(b-a)
        if k % (4 if u < .5 else 2) == 0: put(M, t, heart(1), .5+.35*u)
        put(P, t, filt(st(claw(1, 5, .1)), 1800), .11+.08*u, .3 if i % 2 else -.3)
        if k % 4 == 0: put(P, t, piano((38, 57, 56, 63, 62, 37)[k//4 % 6], .7), .5)
    c = S0('s16')
    for i, m in enumerate((69, 70, 73, 76, 79, 80, 82)): t = c+i*.18; put(M, t, ens(m, b-t, .6, 3000+i*400, .9, .02, trem=9+i*.7, gl=1.2+.25*i, seed=i), .18+.012*i)
    put(M, b-2.0, riser(2.0, 1, 160, 3800, 33, 26), .50)
    # --- depois do silencio: sobe ate a fuga
    a, b = S0('s19'), S0('s20'); c = novo(40.4); put(M, c, boom(1, 36, 1.6, 40, .6), .8); put(M, c, pad([26, 33], b-c, 1, 260, .5, .04, 14), .62); [put(M, a, ens(m, b-a-.03, .7, 3400, .9, .03, trem=12+i, gl=2+.4*i, seed=20+i), .20) for i, m in enumerate((62, 65, 68, 71, 74, 77))]; put(M, a, riser(b-a, 1, 180, 4600, 38, 24), .62)
    for i, t in grade(a, b-.02): u = (t-a)/(b-a); (put(M, t, clap(.4+.6*u, i % 5), .45*u+.1) if u > .5 or i % 2 == 0 else None); (put(M, t, kick(.8), .55) if i % 4 == 0 else None)
    # --- perseguicao: drop
    a, b = S0('s20'), novo(55.1); put(M, a, boom(1, 38, 2.4, 9, 1), 1.0); put(M, a, braam(26, 1.6, 1, 2200), .55); f0 = round(a/(Q/2)); H2 = (26, 26, 29, 32, 33, 34, 37, 33); MEL = (74, 0, 74, 77, 0, 76, 74, 0, 81, 0, 80, 77, 0, 76, 73, 0)
    bateria(a, b, (1, 0, 0, .5, 1, 0, 0, 0, 1, 0, 0, .5, 1, 0, .7, 0), (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, .5), (.6, .3, .9, .3, .6, .3, .9, .3, .6, .3, .9, .3, .6, .5, .9, .5), .86, off=f0 % 16)
    fig = (0, 0, 12, 0, 3, 0, 7, 6, 0, 0, 12, 0, 8, 7, 3, 1)
    for i, t in grade(a, b):
        k = i-f0; u = (t-a)/(b-a); r = H2[min(7, k//10)]
        put(M, t, spic(r+12+fig[k % 16], (1 if k % 8 in (0, 3, 6) else .6)*(.75+.25*u), .11, k), .46); put(M, t, spic(r+24+fig[k % 16], .6+.4*u, .09, k+400), .32)
        if k % 16 in (0, 3, 6, 10, 13): put(M, t, sub808(r+(12 if r < 28 else 0), .26, 1, 2.6), .52)
        if MEL[k % 16]: put(M, t, sino(MEL[k % 16]+(r-26 if r in (29, 32) else 0), .9, .26, k), .40)
        if k % 16 in (0, 10): put(M, t, taiko(1, 56, k, .6), .42)
    for n in ('s22', 's24', 's25', 's26', 's27'): put(M, S0(n), boom(.9, 40, 1.2, int(n[1:]), .8), .5)
    put(M, S0('s26'), riser(b-S0('s26'), 1, 260, 5200, 45, 24), .46)
    # --- alivio, telas, mensagens
    a = S0('s29'); put(P, a+.2, pad([46, 53, 62, 65], 1.4, .7, 720, .5, .6, 15), .46); put(P, a+Q*2, piano(65, .6), .5); put(P, a+Q*5, piano(62, .6), .5); [put(M, a+Q*k, heart(.8), .45) for k in (1, 4)]
    a, b = S0('s30'), S0('s33'); put(M, a, pad([26, 38, 45], b-a, .9, 340, .5, .2, 16), .60); c = novo(59.22); put(M, c-.4, revcym(.4, .8), .5); put(M, c, boom(1, 42, 1.8, 21, .6), .7); put(P, c, pad([57, 64, 69, 76], 1.0, .7, 2400, .3, .6, 17, True), .34)
    for i, t in grade(a, b, 2):
        k = i-round(a/(Q/2)); put(P, t, spic((50, 57, 62, 56)[k % 4], .4+.4*min(1, k/20), .10, k), .24)
        if t > c and k % 8 == 0: put(M, t, kick(.9), .6)
        if t > c and k % 8 == 4: put(M, t, clap(.8, k % 5), .42)
        if t > c and k % 16 in (0, 6, 10): put(M, t, sub808(26 if t < S0('s32') else 32, .40, .9, 2), .42)
    put(M, S0('s31'), braam(26, 1.5, .9, 1200), .50); put(M, S0('s32')-.5, revcym(.5, .9), .5); put(M, S0('s32'), braam(32, 1.6, 1, 1800), .62); put(M, S0('s32'), boom(1, 34, 2.0, 23, .6), .8); [put(M, S0('s32')+.04, ens(m, 1.3, .6, 3000, .5, .1, trem=12, gl=.8, seed=m), .18) for m in (74, 75, 80)]
    # --- gota, a camera sobe, silencio, bote
    a, e = S0('s33')+Q*2, S0('s35')-.04; put(M, a, pad([26, 27], e-a, 1, 260, .8, .04, 18), .66); [put(M, a+.2+i*.22, ens(m, e-a-.2-i*.22, .6, 3200, .9, .03, trem=9+i, gl=2+.5*i, seed=60+i), .17+.01*i) for i, m in enumerate((68, 69, 72, 75, 78, 81, 82))]; put(M, e-1.7, riser(1.7, 1, 170, 4200, 38, 26), .52)
    for i, t in grade(a, e, 1): (put(M, t, heart(1), .7) if i % 2 == 0 or t > e-1 else None)
    z = novo(69.86); put(M, z, riser(F_PRETO-z, 1, 500, 7000, 57, 24), .8); put(P, F_PRETO, boom(1.1, 32, 2.0, 31, 1), 1.0)

# ================= EFEITOS E AMBIENTE =================
def lampz(t0, d, seed, i, v, base=.3):
    """zumbido de lampada acompanhando a mesma falha da imagem (shots.flick)"""
    n = N(d); x = np.zeros(n); t = np.arange(n)/SR; hum = sum(np.sin(2*np.pi*120*k*t)*g for k, g in ((1, .5), (2, .35), (3, .2), (5, .15), (9, .06)))*.25+filt(noise(n, seed), 5000, 12000)*.10; g = np.ones(n); deep = .9 if i in (1, 3) else base
    for f in range(int(t0*FPS), int((t0+d)*FPS)+1):
        T = f/24; r = np.random.default_rng(int(T*24)*31+i*7); s = math.sin(T*7.3+i*7)*math.sin(T*3.1+i*14); off = r.random() < (.55 if s > .35 else .04); a = N(f/FPS-t0); g[max(0, a):max(0, a+int(SR/FPS))] = 1-deep*off
        if off and deep > .5 and 0 <= a: put('sfx', f/FPS, zap(.07, 1, f), v*.7, .3)
    k = np.ones(120)/120; put('amb', t0, fade(hum*np.convolve(g, k, 'same'), .02, .02), v)
def efeitos():
    MAPA[0] = True; _efeitos(); MAPA[0] = False
    for i, g in ((0, .20), (1, .22), (4, .14)): lampz(S0('s15'), S1('s21')-S0('s15'), 7+i, i, g)
    for f in range(TL['s31'][2], TL['s34'][3]):                        # sirene surda em fase com a luz vermelha (1,5 Hz)
        if math.sin(f/24*2*math.pi*1.5) > 0 and not math.sin((f-1)/24*2*math.pi*1.5) > 0: put('sfxH', f/FPS, filt(beep((233,), .27, 0, 1, 1, 2.2), hi=900), .16 if f < TL['s33'][2] else .10)
    interface()
def _efeitos():
    S = 'sfx'; R = 'sfxH'; A = 'amb'                                # sfxH: reverb de galpao/corredor
    # cidade viva
    bed(A, 0, 10.9, lambda d: wind(d, 1, 3, (300, 900)), .16, 0, .05); [put(A, t, bird(int(t*10)), .5) for t in (.5, 1.3, 2.2, 2.9, 3.6, 4.2, 5.4, 6.6, 7.3)]; put(S, 0, whoosh(1.15, 1, 250, 3000, .45, (-.5, .3)), .75); steps(0, 1.85, lambda t: t*1.05, 'conc', .34)
    put(S, 3.02, whoosh(.3, 1, 500, 2600, .6, (.5, -.3), 1), .32); put(S, 4.25, whoosh(.9, 1, 200, 2400, .42, (0, 0), 2), .65); bed(A, 4.6, 8.2, lambda d: wind(d, 1, 8), .34); put(S, 7.75, whoosh(.7, 1, 1800, 260, .5, (0, .4), 3), .5)
    n = N(novo(11.1)-novo(7.9)); tt = np.arange(n)/SR; put(A, 7.9, fade((np.sin(2*np.pi*50*tt)+.6*np.sin(2*np.pi*75.4*tt)+.35*np.sin(2*np.pi*100*tt))*(.75+.25*np.sin(2*np.pi*1.1*tt)), .4, .3), .13); [put(S, t, beep((520,), .22, 0, 1, 1, 1.1), .10, .3) for t in (8.3, 9.3, 10.3)]; put(S, 8.7, step('grass', 1, 3), .4); put(S, 9.05, step('grass', 1, 4), .35)
    # beco a noite
    put(S, 10.72, whoosh(.5, 1, 400, 2600, .4, (.5, -.5), 4), .5); bed(A, 10.9, 18.3, lambda d: wind(d, 1, 12, (140, 420)), .22); q = np.arange(N(novo(18.2)-novo(10.9)))/SR; put(A, 10.9, fade(filt(noise(len(q), 6), 4300, 5200)*(np.maximum(0, np.sin(2*np.pi*17*q))*(np.sin(2*np.pi*.9*q) > -.2)), .5, .3), .16, .5); steps(10.9, 2.7, lambda t: t*1.05, 'wet', .52, seed=20); steps(13.6, 1.15, lambda t: t, 'wet', .50, seed=40); [put(S, t, drip(1, f), .22, p) for t, f, p in ((11.6, 820, -.5), (12.9, 1010, .4), (14.4, 760, -.3), (15.1, 930, .5))]
    put(S, 15.95, step('metal', 1, 6), .7); put(S, 16.10, scrape(1.15), .85, -.15); put(S, 17.2, slam(.35, 1.0, 5, .5), .5, -.3); bed(A, 16.9, 20.3, lambda d: wind(d, 1, 14, (110, 300)), .55, 0, .4, .1); steps(18.1, 2.1, lambda t: t*.95, 'metal', .46, seed=60, bus=R); put(S, 19.75, whoosh(.75, 1, 200, 2200, .62, (0, 0), 5), .55)
    # cidade morta
    bed(A, 20.2, 31.2, lambda d: wind(d, 1, 21), .62); steps(20.2, 2.0, lambda t: t*1.15, 'conc', .52, seed=70); steps(25.6, 2.5, lambda t: t*.98, 'conc', .50, seed=90, pan=.1); [put(R, t, growl(.9, .5, 60, i, .2)*0+0, 0) for i, t in enumerate(())]; [put(R, t, scrape(.9, 1, 30+i), .10, p) for i, (t, p) in enumerate(((22.6, .7), (24.6, -.7), (27.2, .6)))]
    [put(S, t, zap(.10, 1, int(t*50)), .22, p) for t, p in ((20.9, -.4), (21.6, -.4), (22.9, -.4), (26.1, .5), (26.9, .5), (27.6, .5))]; put(S, 28.45, whoosh(.55, 1, 300, 3000, .75, (0, 0), 6), .55); put(R, 28.75, rattle(.9, 1, 12, 22, 3), .42, .1); put(S, 29.62, breath(.55, 1, False, 1), .45); put(S, 30.30, whoosh(.32, 1, 2800, 300, .25, (0, 0), 7), .5); put(R, 30.42, scrape(.35, 1, 50), .12, -.6); put(S, 30.62, breath(.5, 1, True, 2), .40)
    # galeria
    bed(A, 31.2, 45.2, lambda d: wind(d, 1, 33, (90, 240)), .30)
    steps(31.2, 1.6, lambda t: t*1.05, 'tile', .60, seed=110, pan=-.1, bus=R); put(S, 33.1, breath(.7, 1, True, 4), .28); [put(R, t, drip(1, f, int(t)), .42, p) for t, f, p in ((31.9, 700, .4), (33.6, 620, -.3), (35.0, 760, .3), (36.3, 560, .1), (37.3, 690, -.2), (38.35, 540, .2), (39.2, 610, 0), (40.75, 520, -.2))]
    put(R, 35.35, claw(1, 1, .3), .28, -.2); put(R, 36.5, scrape(.5, 1, 60), .16, .1); put(R, 37.05, rattle(.8, 1, 9, 13, 5), .34)
    j0 = -1                                                         # 38.0: so os estalos do pescoco, no mesmo passo da imagem (9 Hz)
    for k in range(2, 14): t = k/9; u = min(1, max(0, (t-.25)/1.15)); w = u*u*(3-2*u); (put(R, 38.0+t, crack(1, k+7), .34+.38*w, .15*(-1)**k) if .01 < w < .995 else None)
    put(R, 38.75, rattle(.85, 1, 8, 15, 8), .55); put(R, 39.55, growl(1.15, 1, 36, 9, .5), .42); put(S, 39.72, breath(.5, 1, False, 7), .36); put(S, 40.10, breath(.35, 1, False, 8), .6); put('mus', 40.38, boom(.8, 38, 1.6, 40, .2), .60); [put(S, t, step('tile', 1, 130+i), .55) for i, t in enumerate((40.62, 40.98, 41.28))]; [put(S, t, breath(.32, 1, i % 2 == 0, 10+i), .42) for i, t in enumerate((40.55, 40.9, 41.25, 41.6, 41.95, 42.3, 42.65, 43.0, 43.3))]; steps(41.45, 2.2, lambda t: t*.8, 'tile', .45, seed=140); put(R, 42.3, growl(1.3, 1, 42, 11, .7), .45)
    # perseguicao
    RUN = 15.5/8.2; V = 17/8.2; put(R, 43.62, screech(1.0, 1, 1), .62, .1); steps(43.65, .95, lambda t: t*2.2, 'tile', .72, 1, seed=200); steps(44.6, .8, lambda t: t*2.1, 'tile', .45, 1, seed=210); scuttle(43.65, .95, lambda t: 15*max(0, t-.12), 6, .60, .6, (.1, 0), seed=1); scuttle(44.6, .8, lambda t: 4+16.5*t, 6, .90, .7, (0, .1), seed=30); put(R, 44.62, growl(.8, 1, 62, 13, 1), .70); put(S, 45.15, whoosh(.45, 1, 300, 3600, .55, (0, 0), 8), .7)
    bed(A, 45.4, 51.7, lambda d: wind(d, 1, 44, (260, 900)), .42, 0, .05)
    for t0, d, o, k in ((45.4, 2.0, 0, 'conc'), (47.4, 1.95, .3, 'conc'), (49.35, 1.2, 0, 'conc'), (50.55, 1.15, .2, 'conc')): steps(t0, d, lambda t, o=o: o+t*RUN, k, .74, 1, seed=int(t0*10))
    scuttle(45.4, 2.0, lambda t: -4+17*t, 6.4, .55, .15, (-.6, -.4), seed=60); scuttle(47.4, 1.95, lambda t: 34.6+16.7*t, 6.4, .65, .15, (-.5, -.7), seed=90); scuttle(50.55, 1.15, lambda t: 81+19*t, 6.4, .55, .1, (.4, .3), seed=120); put(S, 46.2, growl(.9, 1, 66, 15, 1), .42, -.5); put(S, 48.2, screech(.7, 1, 4, 540), .40, -.5); [put(S, t, whoosh(.34, 1, 300, 2600, .5, p, int(t*10)), .42) for t, p in ((45.9, (.7, -.7)), (46.9, (-.7, .7)), (47.35, (.5, -.5)), (48.3, (-.8, .8)), (49.0, (.8, -.8)))]
    put(S, 49.45, slam(.4, .8, 9, .7), .22, -.6); put(S, 49.45, whoosh(.95, 1, 260, 2400, .7, (-.9, .9), 60), .55); put(S, 50.0, screech(.55, 1, 6, 660), .50, 0); put(S, 50.32, slam(.6, 1.0, 11, 1), .62, .6); put(S, 51.55, whoosh(.35, 1, 300, 2800, .5, (0, 0), 61), .5)
    n = N(novo(55.4)-novo(51.55)); q = np.arange(n)/SR; f = 560+190*ss.sawtooth(2*np.pi*q/.78, .5); al = np.tanh((sine(f, n)+.4*sine(f*2, n)+.25*sine(f*3, n))*1.5); put(R, 51.55, fade(filt(al, 300, 3200)*seg(n, (0, .25), (.06, 1), (.86, 1), (.93, .35), (1, .10)), .02, .4), .20)
    steps(51.7, 1.55, lambda t: t*V, 'metal', .74, 1, seed=300, bus=R); steps(53.25, .9, lambda t: .4+t*V, 'metal', .62, 1, seed=320, bus=R); scuttle(51.7, 1.55, lambda t: 13.2+18*t, 6.4, .72, 1, (.2, -.2), seed=150, bus=R); scuttle(53.25, .9, lambda t: 79.5+21.5*t, 6.4, 1.0, 1, (0, 0), seed=190, bus=R); scuttle(54.15, .7, lambda t: 101.5+22*t, 6.4, .8, 1, (-.2, -.1), seed=230, bus=R)
    for t in (51.98, 53.30, 53.95): put(R, t, servo(.30, 1, 90, 230, int(t*10)), .50, .1); put(R, t+.26, slam(.55, 1.2, int(t*7), .5), .46)
    put(R, 52.4, growl(1.0, 1, 70, 17, 1), .55, 0); put(R, 53.35, screech(.75, 1, 8, 700), .50); [put(S, t, breath(.24, 1, i % 2 == 0, 30+i), .34) for i, t in enumerate(np.arange(45.5, 54.2, .265))]
    n = N(.55); put(S, 54.24, fade(filt(noise(n, 77), 700, 5200)*seg(n, (0, .4), (.3, 1), (1, 0)), .01, .1), .9, .2); put(S, 54.35, servo(.42, 1.2, 80, 260, 9), .85, -.1); put(R, 54.69, slam(.5, .8, 21, .5), .55); put(S, 54.72, screech(.42, 1, 12, 760), .70, -.1); put(S, 54.74, claw(1, 91, 1), .8); put(S, 54.86, claw(1, 92, 1), .7); put(S, 55.02, servo(.12, 1.2, 120, 320, 10), .8); put(R, 55.13, slam(1.15, 3.2, 23, 1.2), .95)
    # alivio e sala
    [put(R, t, slam(.4, 1.0, 40+i, .8), g) for i, (t, g) in enumerate(((55.75, .34), (56.6, .20)))]; put(R, 57.2, scrape(.6, 1, 70), .10); [put(S, t, breath(.52, 1, i % 2 == 0, 60+i), g) for i, (t, g) in enumerate(((55.35, .60), (55.75, .55), (56.95, .40), (57.45, .36), (57.95, .26)))]
    n = N(novo(70.5)-novo(57.9)); q = np.arange(n)/SR; fan = filt(noise(n, 91), 90, 900)*.5+.10*np.sin(2*np.pi*98*q)+.07*np.sin(2*np.pi*147.4*q)+.05*np.sin(2*np.pi*196.7*q); put(A, 57.9, fade(fan, .6, .05), .42); steps(57.95, 1.75, lambda t: t*.98, 'metal', .42, seed=340, bus=R)
    for g in range(4): t = 58.25+g*.22; [put(R, t+.018*i, zap(.05, 1, g*9+i), .42, (-.8, -.3, .3, .8)[(g+i) % 4]) for i in range(4)]; n = N(.5); u = np.linspace(0, 1, n); put(S, t, fade(sine(180+900*u**.5, n)*np.exp(-u*5)+.3*sine(15600, n)*np.exp(-u*3)*.1, .003, .1), .16, (-.6, .6)[g % 2])
    put(S, 59.2, slam(.35, 1.0, 51, 1), .5); put(R, 60.80, beep((988, 988, 1319), .10, .05, 1, 1), .62); put(R, 61.9, beep((988, 988, 1319), .10, .05, 1, 1), .34); put(S, 60.72, whoosh(.4, 1, 400, 3200, .3, (0, 0), 70), .4); put(R, 63.0, beep((740, 523, 370), .17, .03, 1, 2, 2.4), .74); put(S, 62.95, zap(.35, 1, 71), .7); put(S, 62.75, whoosh(.4, 1, 3000, 260, .62, (0, 0), 71), .5)
    put(S, 65.62, drip(1, 480, 5), .9, -.2); put(S, 65.64, step('wet', 1, 9), .55, -.2); put(S, 66.05, breath(.5, 1, False, 80), .5); put(R, 66.5, rattle(1.0, 1, 9, 14, 21), .34); put(R, 67.7, growl(1.5, 1, 34, 23, .4), .14)
    for k in range(12, 20): u = min(1, max(0, (k/10-1.15)/.8)); w = u*u*(3-2*u); (put(R, 67.45+k/10, crack(1, k+70), .22+.26*w, .15*(-1)**k) if .01 < w < .99 else None)
    put(R, 69.42, rattle(.42, 1, 14, 26, 25), .55); put(S, 69.80, screech(.72, 1.1, 14, 640), 1.25); put(S, 69.82, screech(.69, 1, 33, 410), .8, -.4); put(S, 69.83, screech(.68, 1, 35, 905), .6, .4); put(S, 69.84, boom(1, 44, .7, 88, 1), .8); put(S, 69.80, whoosh(.72, 1, 240, 4200, .85, (0, 0), 90), 1.1); put(S, 69.86, growl(.66, 1, 74, 27, 1), .9); [put(S, t, claw(1, 95+i, 1), .8, p) for i, (t, p) in enumerate(((69.88, .4), (69.97, -.4), (70.1, .3)))]

def interface():
    """sons da interface estilo jogo (ver finish.py)"""
    S = 'sfx'
    for n, k in HUD_SONS: put(S, S0(n)+k[0], k[1](), k[2])
HUD_SONS = [('s01', (.30, lambda: beep((880, 1175), .06, .02, 1, 1, .6), .30)), ('s09', (.35, lambda: beep((659, 880, 1319), .07, .02, 1, 1, .5), .36)),
            ('s13', (.05, lambda: beep((1568,), .16, 0, 1, 1, 1.4), .5)), ('s20', (.0, lambda: beep((392, 784), .08, .02, 1, 2, 2.0), .42)), ('s29', (.35, lambda: beep((784, 988, 1175), .07, .02, 1, 1, .5), .30))]
def rev(x, h, g): return np.stack([ss.fftconvolve(x[:, k], h[:, k])[:len(x)] for k in (0, 1)], 1)*g
def gate(x, a, b, d=.03):
    """corta o som entre a e b (silencio dramatico)"""
    e = np.ones(len(x)); t = np.arange(len(x))/SR; e *= np.clip((a-t)/d, 0, 1)+np.clip((t-b)/d, 0, 1); return x*np.clip(e, 0, 1)[:, None]
AUT = [('s01', 0, .46), ('s01', .8, .38), ('s05', -.1, .40), ('s05', 0, .52), ('s09', 0, .58), ('s12', -.1, .52), ('s12', 0, .66), ('s15', 0, .56), ('s16', 0, .54), ('s17', -.1, .74), ('s19', 0, .60), ('s20', -.05, .58), ('s20', 0, .60), ('s20', .12, .40), ('s20', .62, .40), ('s21', .1, .44), ('s23', 1.3, .44), ('s24', 0, .64), ('s28', 0, .62), ('s29', 0, .54), ('s31', 0, .60), ('s34', 0, .52), ('s35', -.1, .72)]
VOZ = os.environ.get('VOZ', 'media'); HELIO = VOZ != 'normal'
def arquivo(env, hall):
    """musica de um arquivo: comeca na primeira batida, volume constante, abaixa um pouco (mais na faixa da fala) quando o narrador fala, para na revelacao e no corte final"""
    x, sr = sf.read(ARQ, always_2d=True); x = x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, 1); x = ss.resample_poly(x, SR, sr) if sr != SR else x; m = np.abs(x).max(1); x = x[max(0, int(np.argmax(m > .05*m.max()))-N(.01)):]
    x = np.tile(x, (int(np.ceil(L_/len(x))), 1))[:L_]; x = x/np.sqrt((x[:N(T_END)]**2).mean())*10**(float(os.environ.get('MUSICA_DB', -17))/20)
    fala = np.stack([ss.sosfiltfilt(ss.butter(2, (450, 3800), 'band', fs=SR, output='sos'), x[:, k]) for k in (0, 1)], 1); d = lambda db: 10**(-db*env/20)[:, None]; a, b = (float(v) for v in os.environ.get('MUSICA_BAIXA', '5,9').split(',')); y = (x-fala)*d(a)+fala*d(b)
    t = np.arange(L_)/SR; y = y*np.interp(t, [0, S0('s20'), S0('s20')+.3, S0('s28'), S1('s28'), T_END], [1, 1, 1.18, 1.18, 1, 1])[:, None]                              # um pouco mais alta na perseguicao
    y = gate(y, S0('s17')-.03, novo(40.4)-.02, .05); f = y*np.clip((F_PRETO-t)/.02, 0, 1)[:, None]; eco = f*np.clip((t-F_PRETO+.8)/.05, 0, 1)[:, None]; return f+rev(eco, hall, .30)
TRILHA = os.environ.get('TRILHA', 'liminal')                       # liminal (clima Backrooms), suspense (versoes 2 e 3) ou o caminho de um arquivo de musica
ARQ = TRILHA if os.path.isfile(TRILHA) else ''
if TRILHA == 'liminal': AUT = [('s01', 0, .74), ('s05', 0, .84), ('s09', 0, .90), ('s12', 0, .80), ('s15', 0, .74), ('s17', 0, .74), ('s19', 0, .66), ('s20', 0, .80), ('s20', .12, .50), ('s20', .5, .55), ('s21', .1, .80), ('s24', -.1, .85), ('s24', .15, 1.15), ('s28', 0, 1.10), ('s29', 0, .95), ('s31', 0, .66), ('s32', 0, .50), ('s33', 0, .66), ('s34', 0, .85), ('s35', -.1, .95)]
def main():
    if ARQ: BUS.update(mus=np.zeros((L_, 2)), musL=np.zeros((L_, 2)))
    elif TRILHA == 'liminal': import trilha_liminal as TR; BUS.update(TR.compor(L_, Q, S0, novo, F_PRETO))
    else: musica()
    efeitos(); vo, sr = sf.read(W+'/vo/vo.wav'); assert sr == SR; vo = np.pad(vo, (0, max(0, L_-len(vo))))[:L_]
    # voz: corta grave, presenca, compressao leve
    v = filt(vo, 170 if VOZ == 'helio' else 120) if HELIO else filt(vo, 80); v = v+.45*filt(v, 1800, 6000)-.20*filt(v, 8000, 14000) if HELIO else v+.22*filt(v, 2600, 6500);   # helio: presenca para nao embolar e um pouco menos de chiado
    e = np.sqrt(ss.sosfiltfilt(ss.butter(1, 12, fs=SR, output='sos'), v**2).clip(1e-12)); thr = .075; v = v*np.minimum(1, (thr/np.maximum(e, 1e-6)))**.40; v = v/np.sqrt((v[np.abs(vo) > .02]**2).mean())*.125
    hall, room, tun = ir(2.8, 1, 5200), ir(.55, 2, 7000, .004), ir(1.7, 3, 4200, .008)
    mus = BUS['mus']+rev(BUS['mus'], hall, .13)+BUS['musL']*.85+rev(BUS['musL'], hall, .42); mus = gate(mus, S0('s17')-.03, novo(40.4)-.02); mus = gate(mus, S0('s35')-.06, novo(69.84)-.02)
    sfx = BUS['sfx']+rev(BUS['sfx'], room, .16)+BUS['sfxH']+rev(BUS['sfxH'], tun, .34); amb = gate(BUS['amb'], 69.45, 71.0) if False else BUS['amb']
    env = ss.sosfiltfilt(ss.butter(1, 3.2, fs=SR, output='sos'), (np.abs(vo) > .012).astype(float)).clip(0, 1); duck = lambda db: 10**(-db*env/20)[:, None]
    voz = st(v)/1.0; voz = voz+rev(voz, room, .035); cut = np.clip((F_PRETO-np.arange(L_)/SR)/.012, 0, 1)[:, None]; tail = np.clip((T_END-np.arange(L_)/SR)/.30, 0, 1)[:, None]
    G = dict(voz=1.36 if HELIO else 1.22, mus=.95, sfx=.60 if TRILHA == 'suspense' else .50, amb=.62); D = dict(mus=0, sfx=9.0 if HELIO else 5.0, amb=4.0)
    t = np.arange(L_)/SR; aut = np.interp(t, *zip(*[(S0(n)+d, v) for n, d, v in AUT]+[(T_END, .75)]))[:, None]
    lo = np.stack([ss.sosfiltfilt(ss.butter(2, 260, fs=SR, output='sos'), mus[:, k]) for k in (0, 1)], 1); mus = (lo*duck(10.0)+(mus-lo)*duck(15.0 if HELIO else 12.0))*aut                      # abre espaco para a fala sem sumir com o grave
    if ARQ: mus = arquivo(env, hall)/G['mus']
    fx = dict(voz=voz*G['voz'], mus=mus*G['mus']*duck(D['mus'])*tail, sfx=sfx*G['sfx']*duck(D['sfx'])*cut, amb=amb*G['amb']*duck(D['amb'])*cut)
    n = N(T_END); m = sum(fx.values())[:n]; m = filt(m, 28); pk = np.abs(m).max(); w = N(.005); e = ss.windows.hann(2*w+1); from scipy.ndimage import maximum_filter1d; g = np.minimum(1, .84/np.maximum(maximum_filter1d(np.abs(m).max(1), 2*w+1), 1e-6)); g = -maximum_filter1d(-g, N(.03)); g = ss.fftconvolve(np.pad(g, w, mode='edge'), e/e.sum(), 'valid'); m = m*g[:, None]
    for k, x in fx.items(): sf.write(f'{W}/vo/stem_{k}.wav', x[:n].astype(np.float32), SR, subtype='FLOAT')
    sf.write(W+'/vo/mix_raw.wav', m.astype(np.float32), SR, subtype='FLOAT'); print('pico', round(float(pk), 2))
    ms = sum(x for k, x in fx.items() if k != 'mus')[:n]; ms = filt(ms, 28); ms *= np.minimum(1, .84/max(1e-6, np.abs(ms).max())) if np.abs(ms).max() > .84 else 1; sf.write(W+'/vo/mix_sem_musica.wav', ms.astype(np.float32), SR, subtype='FLOAT')
    if '-v' not in sys.argv: return
    for a in np.arange(0, T_END, 2.6):
        i, j = N(a), min(n, N(a+2.6)); print('%5.1f ' % a+' '.join('%s %6.1f' % (k, 20*np.log10(np.sqrt((x[i:j]**2).mean())+1e-9)) for k, x in fx.items()))
if __name__ == '__main__': main()
