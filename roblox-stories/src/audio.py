"""Trilha original + efeitos + ambiente + narracao, no tempo exato dos planos (shots.py). Saida: $RB_WORK/vo/mix.wav e as faixas separadas."""
import os, sys, math, json, numpy as np, scipy.signal as ss, soundfile as sf
from synth import *
W = os.environ['RB_WORK']; T_END = 72.8; BUS = {}; L_ = N(T_END)+SR*6
def put(b, t, x, g=1., pan=0.):
    x = st(x, pan)*g; o = BUS.setdefault(b, np.zeros((L_, 2))); i = N(t); j = max(0, -i); i = max(0, i); e = min(L_, i+len(x)-j); o[i:e] += x[j:j+e-i]
def cross(fn, d, off=0., per=1., dt=1/480):
    """instantes em que fn(t)/per+off cruza um inteiro"""
    t = np.arange(0, d, dt); v = np.floor(np.array([fn(q) for q in t])/per+off); return [float(t[i]) for i in np.nonzero(np.diff(v) != 0)[0]+1]
def steps(t0, d, ph, kind, v=.5, run=0, pan=0., bus='sfx', seed=0):
    for i, t in enumerate(cross(ph, d, .5, .5)): put(bus, t0+t, step(kind, 1, seed+i, run), v*(.88+.24*((i*7) % 5)/5), pan+(.08 if i % 2 else -.08))
def scuttle(t0, d, s, stride, v=.5, metal=.5, pan=(0, 0), bus='sfx', seed=0):
    for k, o in enumerate((0, .08, .5, .58)):
        for i, t in enumerate(cross(s, d, o, stride)): put(bus, t0+t, claw(1, seed+i*4+k, metal), v*(1 if k in (0, 2) else .7), pan[0]+(pan[1]-pan[0])*t/d+(.25 if k < 2 else -.25))

# ================= MUSICA (re menor; tema de caixinha proprio) =================
TEMA = [74, 81, 77, 76, 74, 69, 73, 74]
def musica():
    M = 'mus'; P = 'musL'                                          # musL: vai mais para o reverb
    put(M, 0, boom(1, 40, 2.6, 1, .6), .75); put(M, 0, ens(38, 2.6, .5, 900, .05, 1.2), .5)
    for r, t0 in enumerate((.35, 2.75, 5.15)):
        for i, m in enumerate(TEMA): put(P, t0+i*.30, box(m+(0 if r < 2 else (0, 0, 0, 1, 0, 0, 0, -1)[i]), .8, 0, i+r), .42)
    put(M, .2, pad([50, 57, 65], 4.2, .5, 620, 1.0, .8), .42)
    put(M, 4.6, boom(1, 34, 3.4, 2, .35), .95); put(M, 4.6, ens(34, 3.4, 1, 850, .08, .8), .85); put(M, 4.6, pad([46, 53, 58, 65], 3.2, .8, 900, .3, .7, 3), .60); put(M, 4.62, braam(34, 3.0, .7, 900), .38)
    put(M, 8.1, pad([43, 50, 58, 62], 1.5, .7, 700, .3, .5, 4), .5); put(M, 9.5, pad([45, 52, 61, 64], 1.5, .8, 900, .3, .25, 5), .55); put(M, 9.5, ens(33, 1.4, 1, 700, .2, .2), .6); put(M, 9.7, revcym(1.2, .5), .5)
    # beco: relogio, piano esparso, corda grave
    put(M, 10.9, boom(.8, 40, 2, 3, .4), .6); put(M, 10.9, pad([38, 45], 9.2, .8, 380, 1., .6, 6), .62)
    for i in range(18): t = 11.1+i*.5; put(P, t, filt(st(claw(1, 5, .1)), 1800), .13*(1 if i % 2 else .7), .3 if i % 2 else -.3)
    for t, m, v in ((11.0, 62, .7), (12.0, 69, .5), (13.0, 68, .6), (13.6, 50, .8), (14.6, 65, .5), (15.2, 64, .55), (15.75, 44, .8)): put(P, t, piano(m, v), .62)
    put(M, 15.75, ens(69, 1.5, .5, 2600, 1.1, .2, trem=11, gl=1), .30); put(M, 15.75, ens(74, 1.5, .5, 2600, 1.1, .2, trem=12, gl=2, seed=4), .24); put(M, 16.0, riser(1.25, .6, 200, 2400, 38, 12), .34)
    put(P, 17.25, pad([58, 65, 69, 76], 1.6, .8, 2200, .12, 1.3, 7, True), .50); put(M, 17.25, boom(.7, 44, 2, 5, .2), .5); [put(P, 17.3+i*.09, box(m, .7, 0, i), .30) for i, m in enumerate((70, 74, 77, 81, 86))]
    [put(M, t, heart(.9), .55) for t in (18.25, 19.15)]; put(M, 18.9, revcym(1.32, .9), .55)
    # cidade morta: o mesmo tema, lento e desafinado
    put(M, 20.2, boom(1, 36, 3.2, 6, .4), .85); put(M, 20.2, pad([38, 45, 53], 8.2, .8, 460, .4, .8, 8), .58); put(M, 23.35, pad([57, 62, 65, 69], 2.2, .6, 1500, .5, 1.2, 9, True), .42)
    for i, m in enumerate(TEMA[:7]+[70]): put(P, 21.7+i*.62, box(m-12 if i % 3 == 2 else m, .8, .012, i), .34)
    for t, m in ((25.6, 50), (26.6, 56), (27.4, 49)): put(P, t, piano(m, .8), .6)
    put(M, 28.1, braam(26, 1.6, .9, 700), .52); [put(M, 28.35, ens(m, 1.12, .6, 3600, .9, .06, trem=13, gl=1.5, seed=m), .22) for m in (80, 81, 84, 87)]; put(M, 28.5, riser(1.05, .6, 300, 3200, 45, 14), .32)
    put(M, 29.55, heart(1), .9); put(M, 29.55, taiko(.9, 50, 3, 1.2), .55)
    # galeria: tensao que cresce e PARA de repente em 37.9
    put(M, 31.2, pad([26, 38], 6.72, 1, 300, .8, .02, 10), .70); put(M, 31.2, pad([39], 6.72, .7, 340, 2.5, .02, 12), .36)
    for t, m, v in ((31.3, 38, .9), (32.3, 57, .5), (33.1, 56, .55), (34.35, 37, .9), (35.3, 63, .5), (36.1, 62, .55)): put(P if t < 35 else M, t, piano(m, v), .60)
    for i, m in enumerate((69, 70, 73, 76, 79, 80, 82)): t = 34.35+i*.28; put(M, t, ens(m, 37.9-t, .6, 3000+i*400, 1.6, .02, trem=9+i*.7, gl=1.2+.25*i, seed=i), .17+.012*i)
    put(M, 34.9, riser(3.0, .9, 160, 3600, 33, 26), .46); [put(M, t, heart(1), .55+.06*i) for i, t in enumerate((34.4, 35.3, 36.1, 36.8, 37.4))]
    # depois do silencio: sobe ate a fuga
    put(M, 40.55, pad([26, 33], 3.0, 1, 260, 1.4, .05, 14), .62); [put(M, 41.45, ens(m, 2.15, .7, 3400, 1.5, .04, trem=12+i, gl=2+.4*i, seed=20+i), .19) for i, m in enumerate((62, 65, 68, 71, 74, 77))]
    put(M, 41.6, riser(2.04, 1, 180, 4200, 38, 24), .60); [put(M, t, heart(1), .7) for t in (41.5, 42.1, 42.65, 43.1, 43.4)]
    # ---- perseguicao: 150 bpm, semicolcheias de 0,1 s ----
    A, B = 43.65, 55.10; put(M, A, boom(1, 38, 2.4, 9, 1), 1.0); put(M, A, braam(26, 1.7, 1, 2200), .55)
    har = [(43.65, 38, (62, 65, 69)), (45.45, 38, (62, 65, 70)), (47.45, 41, (65, 68, 72)), (49.35, 44, (68, 71, 74)), (50.55, 45, (69, 73, 76)), (51.75, 46, (70, 74, 77)), (53.25, 49, (73, 76, 79)), (54.15, 45, (69, 73, 79)), (B, 0, ())]
    fig = (0, 0, 12, 0, 3, 0, 7, 6, 0, 0, 12, 0, 8, 7, 3, 1); drum = (1, 0, .45, .8, 0, .35, .9, .3, 1, 0, .45, .8, .5, .9, .6, .8); n = int(round((B-A)/.1))
    for i in range(n):
        t = A+i*.1; root, ch = [(r, c) for (a, r, c), (b, _, _) in zip(har, har[1:]) if a-.02 <= t < b-.02][0]; u = i/n; ac = 1 if i % 8 in (0, 3, 6) else .62
        put(M, t, spic(root+fig[i % 16], ac*(.75+.25*u), .13, i), .60); put(M, t, spic(root+12+fig[i % 16], ac*(.6+.4*u), .10, i+400), .42)
        if i % 4 == 2 or (u > .6 and i % 2): put(M, t, spic(ch[i//2 % 3]+12, .7, .09, i+800), .30*(.6+.5*u))
        if drum[i % 16]: put(M, t, taiko(drum[i % 16], (62, 74, 88)[i % 3], i, .5), .54)
        if i % 4 == 0: put(M, t, filt(st(noise(N(.05), i)*np.exp(-np.arange(N(.05))/500)), 6000), .5, .2)
        if i % 2 == 0: k = N(.19); q = np.arange(k)/SR; put(M, t, fade(filt(saw(mid(root-12 if root > 43 else root), k), hi=380)*np.exp(-q/.16), .004, .02), .42)
    for (a, r, c), (b, _, _) in zip(har, har[1:]): [put(M, a, ens(m+12, b-a-.05, .6, 4200, .12, .08, trem=0 if j else 14, gl=(0, .5, 1)[j], seed=a.__hash__() % 97+j), .15) for j, m in enumerate(c)]; put(M, a, taiko(1, 46, int(a), 1.3), .62)
    for t in (45.4, 50.05, 51.7, 53.25): put(M, t, boom(.9, 40, 1.4, int(t), .8), .55)
    put(M, 52.6, riser(2.45, 1, 260, 5200, 45, 24), .50)
    # alivio, telas, mensagens
    put(P, 55.9, pad([46, 53, 62, 65], 1.9, .7, 720, .9, 1.0, 15), .46); put(P, 56.4, piano(65, .5), .5); put(P, 57.2, piano(62, .5), .5)
    put(M, 57.95, pad([26, 38, 45], 7.1, .9, 330, 1.2, .5, 16), .62); put(P, 59.3, pad([57, 64, 69, 76], 1.5, .7, 2400, .7, .9, 17, True), .34); put(M, 59.0, revcym(.32, .7), .5); put(M, 59.22, boom(.9, 42, 2.0, 21, .5), .6)
    for i in range(32): t = 58.6+i*.2; put(P, t, spic((50, 57, 62, 56)[i % 4], .35+.3*min(1, i/20), .12, i), .22)
    put(M, 60.8, braam(26, 2.0, .85, 1100), .50); put(M, 62.4, revcym(.6, .9), .5); put(M, 63.0, braam(32, 2.1, 1, 1700), .62); put(M, 63.0, boom(1, 34, 2.6, 23, .6), .8); [put(M, 63.05, ens(m, 1.95, .6, 3000, .8, .12, trem=12, gl=.8, seed=m), .17) for m in (74, 75, 80)]
    # gota... e a camera sobe
    put(M, 65.75, pad([26, 27], 3.5, 1, 260, 1.4, .06, 18), .66); [put(M, 66.1+i*.35, ens(m, 69.28-66.1-i*.35, .6, 3200, 1.5, .03, trem=9+i, gl=2+.5*i, seed=60+i), .16+.01*i) for i, m in enumerate((68, 69, 72, 75, 78, 81, 82))]; put(M, 67.0, riser(2.28, 1, 170, 4200, 38, 26), .52); [put(M, t, heart(1), .7) for t in (66.3, 67.1, 67.8, 68.4, 68.9)]
    # 69.3 -> silencio -> 69.86 bote -> 70.5 preto
    put(M, 69.84, riser(.64, 1, 500, 7000, 57, 24), .8); put(P, 70.5, boom(1.1, 32, 3.0, 31, 1), 1.15); put(M, 70.5, braam(26, 1.8, 1, 1500), .60)
    for i, m in enumerate((74, 69, 73)): put(P, 71.15+i*.36, box(m, .8, .012, i), .42)

# ================= EFEITOS E AMBIENTE =================
def lampz(t0, d, seed, i, v, base=.3):
    """zumbido de lampada acompanhando a mesma falha da imagem (shots.flick)"""
    n = N(d); x = np.zeros(n); t = np.arange(n)/SR; hum = sum(np.sin(2*np.pi*120*k*t)*g for k, g in ((1, .5), (2, .35), (3, .2), (5, .15), (9, .06)))*.25+filt(noise(n, seed), 5000, 12000)*.10; g = np.ones(n); deep = .9 if i in (1, 3) else base
    for f in range(int(t0*24), int((t0+d)*24)+1):
        T = f/24; r = np.random.default_rng(int(T*24)*31+i*7); s = math.sin(T*7.3+i*7)*math.sin(T*3.1+i*14); off = r.random() < (.55 if s > .35 else .04); a = N(T-t0); g[max(0, a):max(0, a+SR//24)] = 1-deep*off
        if off and deep > .5 and 0 <= a: put('sfx', T, zap(.07, 1, f), v*.7, .3)
    k = np.ones(120)/120; put('amb', t0, fade(hum*np.convolve(g, k, 'same'), .02, .02), v)
def efeitos():
    S = 'sfx'; R = 'sfxH'; A = 'amb'                                # sfxH: reverb de galpao/corredor
    # cidade viva
    put(A, 0, fade(wind(11.0, 1, 3, (300, 900)), .05, .25), .16); [put(A, t, bird(int(t*10)), .5) for t in (.5, 1.3, 2.2, 2.9, 3.6, 4.2, 5.4, 6.6, 7.3)]; put(S, 0, whoosh(1.15, 1, 250, 3000, .45, (-.5, .3)), .75); steps(0, 1.85, lambda t: t*1.05, 'conc', .34)
    put(S, 3.02, whoosh(.3, 1, 500, 2600, .6, (.5, -.3), 1), .32); put(S, 4.25, whoosh(.9, 1, 200, 2400, .42, (0, 0), 2), .65); put(A, 4.6, fade(wind(3.6, 1, 8), .2, .3), .34); put(S, 7.75, whoosh(.7, 1, 1800, 260, .5, (0, .4), 3), .5)
    n = N(3.2); tt = np.arange(n)/SR; put(A, 7.9, fade((np.sin(2*np.pi*50*tt)+.6*np.sin(2*np.pi*75.4*tt)+.35*np.sin(2*np.pi*100*tt))*(.75+.25*np.sin(2*np.pi*1.1*tt)), .4, .3), .13); [put(S, t, beep((520,), .22, 0, 1, 1, 1.1), .10, .3) for t in (8.3, 9.3, 10.3)]; put(S, 8.7, step('grass', 1, 3), .4); put(S, 9.05, step('grass', 1, 4), .35)
    # beco a noite
    put(S, 10.72, whoosh(.5, 1, 400, 2600, .4, (.5, -.5), 4), .5); put(A, 10.9, fade(wind(7.4, 1, 12, (140, 420)), .3, .4), .22); q = np.arange(N(7.3))/SR; put(A, 10.9, fade(filt(noise(len(q), 6), 4300, 5200)*(np.maximum(0, np.sin(2*np.pi*17*q))*(np.sin(2*np.pi*.9*q) > -.2)), .5, .3), .16, .5); steps(10.9, 2.7, lambda t: t*1.05, 'wet', .52, seed=20); steps(13.6, 1.15, lambda t: t, 'wet', .50, seed=40); [put(S, t, drip(1, f), .22, p) for t, f, p in ((11.6, 820, -.5), (12.9, 1010, .4), (14.4, 760, -.3), (15.1, 930, .5))]
    put(S, 15.95, step('metal', 1, 6), .7); put(S, 16.10, scrape(1.15), .85, -.15); put(S, 17.2, slam(.35, 1.0, 5, .5), .5, -.3); put(A, 16.9, fade(wind(3.4, 1, 14, (110, 300)), .5, .1), .55); steps(18.1, 2.1, lambda t: t*.95, 'metal', .46, seed=60, bus=R); put(S, 19.75, whoosh(.75, 1, 200, 2200, .62, (0, 0), 5), .55)
    # cidade morta
    put(A, 20.2, fade(wind(11.05, 1, 21), .25, .3), .62); steps(20.2, 2.0, lambda t: t*1.15, 'conc', .52, seed=70); steps(25.6, 2.5, lambda t: t*.98, 'conc', .50, seed=90, pan=.1); [put(R, t, growl(.9, .5, 60, i, .2)*0+0, 0) for i, t in enumerate(())]; [put(R, t, scrape(.9, 1, 30+i), .10, p) for i, (t, p) in enumerate(((22.6, .7), (24.6, -.7), (27.2, .6)))]
    [put(S, t, zap(.10, 1, int(t*50)), .22, p) for t, p in ((20.9, -.4), (21.6, -.4), (22.9, -.4), (26.1, .5), (26.9, .5), (27.6, .5))]; put(S, 28.45, whoosh(.55, 1, 300, 3000, .75, (0, 0), 6), .55); put(R, 28.75, rattle(.9, 1, 12, 22, 3), .42, .1); put(S, 29.62, breath(.55, 1, False, 1), .45); put(S, 30.30, whoosh(.32, 1, 2800, 300, .25, (0, 0), 7), .5); put(R, 30.42, scrape(.35, 1, 50), .12, -.6); put(S, 30.62, breath(.5, 1, True, 2), .40)
    # galeria
    put(A, 31.2, fade(wind(13.8, 1, 33, (90, 240)), .3, .2), .30)
    for i, g in ((0, .20), (1, .22), (4, .14)): lampz(31.2, 14.2, 7+i, i, g)
    steps(31.2, 1.6, lambda t: t*1.05, 'tile', .60, seed=110, pan=-.1, bus=R); put(S, 33.1, breath(.7, 1, True, 4), .28); [put(R, t, drip(1, f, int(t)), .42, p) for t, f, p in ((31.9, 700, .4), (33.6, 620, -.3), (35.0, 760, .3), (36.3, 560, .1), (37.3, 690, -.2), (38.35, 540, .2), (39.2, 610, 0), (40.75, 520, -.2))]
    put(R, 35.35, claw(1, 1, .3), .28, -.2); put(R, 36.5, scrape(.5, 1, 60), .16, .1); put(R, 37.05, rattle(.8, 1, 9, 13, 5), .34)
    j0 = -1                                                         # 38.0: so os estalos do pescoco, no mesmo passo da imagem (9 Hz)
    for k in range(2, 14): t = k/9; u = min(1, max(0, (t-.25)/1.15)); w = u*u*(3-2*u); (put(R, 38.0+t, crack(1, k+7), .34+.38*w, .15*(-1)**k) if .01 < w < .995 else None)
    put(R, 38.75, rattle(.85, 1, 8, 15, 8), .55); put(R, 39.55, growl(1.15, 1, 36, 9, .5), .42); put(S, 39.72, breath(.5, 1, False, 7), .36); put(S, 40.10, breath(.35, 1, False, 8), .6); put('mus', 40.38, boom(.8, 38, 1.6, 40, .2), .60); [put(S, t, step('tile', 1, 130+i), .55) for i, t in enumerate((40.62, 40.98, 41.28))]; [put(S, t, breath(.32, 1, i % 2 == 0, 10+i), .42) for i, t in enumerate((40.55, 40.9, 41.25, 41.6, 41.95, 42.3, 42.65, 43.0, 43.3))]; steps(41.45, 2.2, lambda t: t*.8, 'tile', .45, seed=140); put(R, 42.3, growl(1.3, 1, 42, 11, .7), .45)
    # perseguicao
    RUN = 15.5/8.2; V = 17/8.2; put(R, 43.62, screech(1.0, 1, 1), .62, .1); steps(43.65, .95, lambda t: t*2.2, 'tile', .72, 1, seed=200); steps(44.6, .8, lambda t: t*2.1, 'tile', .45, 1, seed=210); scuttle(43.65, .95, lambda t: 15*max(0, t-.12), 6, .60, .6, (.1, 0), seed=1); scuttle(44.6, .8, lambda t: 4+16.5*t, 6, .90, .7, (0, .1), seed=30); put(R, 44.62, growl(.8, 1, 62, 13, 1), .70); put(S, 45.15, whoosh(.45, 1, 300, 3600, .55, (0, 0), 8), .7)
    put(A, 45.4, fade(wind(6.3, 1, 44, (260, 900)), .05, .2), .42)
    for t0, d, o, k in ((45.4, 2.0, 0, 'conc'), (47.4, 1.95, .3, 'conc'), (49.35, 1.2, 0, 'conc'), (50.55, 1.15, .2, 'conc')): steps(t0, d, lambda t, o=o: o+t*RUN, k, .74, 1, seed=int(t0*10))
    scuttle(45.4, 2.0, lambda t: -4+17*t, 6.4, .55, .15, (-.6, -.4), seed=60); scuttle(47.4, 1.95, lambda t: 34.6+16.7*t, 6.4, .65, .15, (-.5, -.7), seed=90); scuttle(50.55, 1.15, lambda t: 81+19*t, 6.4, .55, .1, (.4, .3), seed=120); put(S, 46.2, growl(.9, 1, 66, 15, 1), .42, -.5); put(S, 48.2, screech(.7, 1, 4, 540), .40, -.5); [put(S, t, whoosh(.34, 1, 300, 2600, .5, p, int(t*10)), .42) for t, p in ((45.9, (.7, -.7)), (46.9, (-.7, .7)), (47.35, (.5, -.5)), (48.3, (-.8, .8)), (49.0, (.8, -.8)))]
    put(S, 49.45, slam(.4, .8, 9, .7), .22, -.6); put(S, 49.45, whoosh(.95, 1, 260, 2400, .7, (-.9, .9), 60), .55); put(S, 50.0, screech(.55, 1, 6, 660), .50, 0); put(S, 50.32, slam(.6, 1.0, 11, 1), .62, .6); put(S, 51.55, whoosh(.35, 1, 300, 2800, .5, (0, 0), 61), .5)
    n = N(4.05); q = np.arange(n)/SR; f = 560+190*ss.sawtooth(2*np.pi*q/.78, .5); al = np.tanh((sine(f, n)+.4*sine(f*2, n)+.25*sine(f*3, n))*1.5); put(R, 51.55, fade(filt(al, 300, 3200)*seg(n, (0, .25), (.06, 1), (.86, 1), (.93, .35), (1, .10)), .02, .4), .20)
    steps(51.7, 1.55, lambda t: t*V, 'metal', .74, 1, seed=300, bus=R); steps(53.25, .9, lambda t: .4+t*V, 'metal', .62, 1, seed=320, bus=R); scuttle(51.7, 1.55, lambda t: 11.5+18.6*t, 6.4, .72, 1, (.2, -.2), seed=150, bus=R); scuttle(53.25, .9, lambda t: 79.5+21.5*t, 6.4, 1.0, 1, (0, 0), seed=190, bus=R); scuttle(54.15, .7, lambda t: 101.5+22*t, 6.4, .8, 1, (-.2, -.1), seed=230, bus=R)
    for t in (51.98, 53.30, 53.95): put(R, t, servo(.30, 1, 90, 230, int(t*10)), .50, .1); put(R, t+.26, slam(.55, 1.2, int(t*7), .5), .46)
    put(R, 52.4, growl(1.0, 1, 70, 17, 1), .55, 0); put(R, 53.35, screech(.75, 1, 8, 700), .50); [put(S, t, breath(.24, 1, i % 2 == 0, 30+i), .34) for i, t in enumerate(np.arange(45.5, 54.2, .265))]
    n = N(.55); put(S, 54.24, fade(filt(noise(n, 77), 700, 5200)*seg(n, (0, .4), (.3, 1), (1, 0)), .01, .1), .9, .2); put(S, 54.35, servo(.42, 1.2, 80, 260, 9), .85, -.1); put(R, 54.69, slam(.5, .8, 21, .5), .55); put(S, 54.72, screech(.42, 1, 12, 760), .70, -.1); put(S, 54.74, claw(1, 91, 1), .8); put(S, 54.86, claw(1, 92, 1), .7); put(S, 55.02, servo(.12, 1.2, 120, 320, 10), .8); put(R, 55.13, slam(1.15, 3.2, 23, 1.2), .95)
    # alivio e sala
    [put(R, t, slam(.4, 1.0, 40+i, .8), g) for i, (t, g) in enumerate(((55.75, .34), (56.6, .20)))]; put(R, 57.2, scrape(.6, 1, 70), .10); [put(S, t, breath(.52, 1, i % 2 == 0, 60+i), g) for i, (t, g) in enumerate(((55.35, .60), (55.75, .55), (56.95, .40), (57.45, .36), (57.95, .26)))]
    n = N(12.4); q = np.arange(n)/SR; fan = filt(noise(n, 91), 90, 900)*.5+.10*np.sin(2*np.pi*98*q)+.07*np.sin(2*np.pi*147.4*q)+.05*np.sin(2*np.pi*196.7*q); put(A, 57.9, fade(fan, .6, .05), .42); steps(57.95, 1.75, lambda t: t*.98, 'metal', .42, seed=340, bus=R)
    for g in range(4): t = 58.25+g*.22; [put(R, t+.018*i, zap(.05, 1, g*9+i), .42, (-.8, -.3, .3, .8)[(g+i) % 4]) for i in range(4)]; n = N(.5); u = np.linspace(0, 1, n); put(S, t, fade(sine(180+900*u**.5, n)*np.exp(-u*5)+.3*sine(15600, n)*np.exp(-u*3)*.1, .003, .1), .16, (-.6, .6)[g % 2])
    put(S, 59.2, slam(.35, 1.0, 51, 1), .5); put(R, 60.80, beep((988, 988, 1319), .10, .05, 1, 1), .62); put(R, 61.9, beep((988, 988, 1319), .10, .05, 1, 1), .34); put(S, 60.72, whoosh(.4, 1, 400, 3200, .3, (0, 0), 70), .4); put(R, 63.0, beep((740, 523, 370), .17, .03, 1, 2, 2.4), .74); put(S, 62.95, zap(.35, 1, 71), .7); put(S, 62.75, whoosh(.4, 1, 3000, 260, .62, (0, 0), 71), .5)
    for f in range(int(60.8*24), int(69.55*24)):                       # sirene surda em fase com a luz vermelha (1,5 Hz)
        if math.sin(f/24*2*math.pi*1.5) > 0 and not math.sin((f-1)/24*2*math.pi*1.5) > 0: put(R, f/24, filt(beep((233,), .27, 0, 1, 1, 2.2), hi=900), .16 if f/24 < 65 else .10)
    put(S, 65.62, drip(1, 480, 5), .9, -.2); put(S, 65.64, step('wet', 1, 9), .55, -.2); put(S, 66.05, breath(.5, 1, False, 80), .5); put(R, 66.5, rattle(1.0, 1, 9, 14, 21), .34); put(R, 67.7, growl(1.5, 1, 34, 23, .4), .14)
    for k in range(12, 20): u = min(1, max(0, (k/10-1.15)/.8)); w = u*u*(3-2*u); (put(R, 67.45+k/10, crack(1, k+70), .22+.26*w, .15*(-1)**k) if .01 < w < .99 else None)
    put(R, 69.42, rattle(.42, 1, 14, 26, 25), .55); put(S, 69.80, screech(.72, 1.1, 14, 640), 1.25); put(S, 69.82, screech(.69, 1, 33, 410), .8, -.4); put(S, 69.83, screech(.68, 1, 35, 905), .6, .4); put(S, 69.84, boom(1, 44, .7, 88, 1), .8); put(S, 69.80, whoosh(.72, 1, 240, 4200, .85, (0, 0), 90), 1.1); put(S, 69.86, growl(.66, 1, 74, 27, 1), .9); [put(S, t, claw(1, 95+i, 1), .8, p) for i, (t, p) in enumerate(((69.88, .4), (69.97, -.4), (70.1, .3)))]

def rev(x, h, g): return np.stack([ss.fftconvolve(x[:, k], h[:, k])[:len(x)] for k in (0, 1)], 1)*g
def gate(x, a, b, d=.03):
    """corta o som entre a e b (silencio dramatico)"""
    e = np.ones(len(x)); t = np.arange(len(x))/SR; e *= np.clip((a-t)/d, 0, 1)+np.clip((t-b)/d, 0, 1); return x*np.clip(e, 0, 1)[:, None]
def main():
    musica(); efeitos(); vo, sr = sf.read(W+'/vo/vo.wav'); assert sr == SR; vo = np.pad(vo, (0, max(0, L_-len(vo))))[:L_]
    # voz: corta grave, presenca, compressao leve
    v = filt(vo, 80); v = v+.22*filt(v, 2600, 6500); e = np.sqrt(ss.sosfiltfilt(ss.butter(1, 12, fs=SR, output='sos'), v**2).clip(1e-12)); thr = .075; v = v*np.minimum(1, (thr/np.maximum(e, 1e-6)))**.40; v = v/np.sqrt((v[np.abs(vo) > .02]**2).mean())*.125
    hall, room, tun = ir(2.8, 1, 5200), ir(.55, 2, 7000, .004), ir(1.7, 3, 4200, .008)
    mus = BUS['mus']+rev(BUS['mus'], hall, .13)+BUS['musL']*.85+rev(BUS['musL'], hall, .42); mus = gate(mus, 37.92, 40.36); mus = gate(mus, 69.32, 69.80)
    sfx = BUS['sfx']+rev(BUS['sfx'], room, .16)+BUS['sfxH']+rev(BUS['sfxH'], tun, .34); amb = gate(BUS['amb'], 69.45, 71.0) if False else BUS['amb']
    env = ss.sosfiltfilt(ss.butter(1, 3.2, fs=SR, output='sos'), (np.abs(vo) > .012).astype(float)).clip(0, 1); duck = lambda db: 10**(-db*env/20)[:, None]
    voz = st(v)/1.0; voz = voz+rev(voz, room, .035); cut = np.clip((70.5-np.arange(L_)/SR)/.012, 0, 1)[:, None]; tail = np.clip((T_END-np.arange(L_)/SR)/.7, 0, 1)[:, None]
    G = dict(voz=1.0, mus=1.0, sfx=.66, amb=.62); D = dict(mus=0, sfx=3.0, amb=4.0)
    t = np.arange(L_)/SR; aut = np.interp(t, *zip((0, .52), (1.6, .40), (4.5, .40), (4.6, .44), (8, .40), (10.9, .52), (16, .52), (20.2, .50), (23.3, .46), (28.0, .52), (28.1, .66), (31.1, .60), (31.3, .56), (34.3, .50), (37.9, .72), (40.4, .60), (43.6, .56), (43.65, .52), (45.0, .54), (45.4, .64), (47.1, .62), (47.2, .42), (49.95, .42), (50.1, .66), (55.1, .66), (55.6, .55), (60.7, .58), (63, .60), (65.2, .60), (67.5, .48), (69.0, .50), (69.3, .72), (69.8, .75), (72.8, .75)))[:, None]
    lo = np.stack([ss.sosfiltfilt(ss.butter(2, 260, fs=SR, output='sos'), mus[:, k]) for k in (0, 1)], 1); mus = (lo*duck(5.0)+(mus-lo)*duck(11.0))*aut                      # abre espaco para a fala sem sumir com o grave
    fx = dict(voz=voz*G['voz'], mus=mus*G['mus']*duck(D['mus'])*tail, sfx=sfx*G['sfx']*duck(D['sfx'])*cut, amb=amb*G['amb']*duck(D['amb'])*cut)
    n = N(T_END); m = sum(fx.values())[:n]; m = filt(m, 28); pk = np.abs(m).max(); w = N(.005); e = ss.windows.hann(2*w+1); from scipy.ndimage import maximum_filter1d; g = np.minimum(1, .84/np.maximum(maximum_filter1d(np.abs(m).max(1), 2*w+1), 1e-6)); g = -maximum_filter1d(-g, N(.03)); g = ss.fftconvolve(np.pad(g, w, mode='edge'), e/e.sum(), 'valid'); m = m*g[:, None]
    for k, x in fx.items(): sf.write(f'{W}/vo/stem_{k}.wav', x[:n].astype(np.float32), SR, subtype='FLOAT')
    sf.write(W+'/vo/mix_raw.wav', m.astype(np.float32), SR, subtype='FLOAT'); print('pico', round(float(pk), 2))
    if '-v' not in sys.argv: return
    for a in np.arange(0, T_END, 2.6):
        i, j = N(a), min(n, N(a+2.6)); print('%5.1f ' % a+' '.join('%s %6.1f' % (k, 20*np.log10(np.sqrt((x[i:j]**2).mean())+1e-9)) for k, x in fx.items()))
if __name__ == '__main__': main()
