"""Narrador (3a pessoa) na linha do tempo nova: corta as frases da gravacao, acelera um pouco e grava vo.wav + words.json (legendas). Ninguem fala em cena."""
import os, json, re, subprocess, sys, numpy as np, soundfile as sf, tempo as TP, voz_fina as VF
W = os.environ['RB_WORK']; HELIO = VF.VOZ != 'normal'; ALTO = {'saiu correndo!': 1.18, 'e dizem que lá fora é muito perigoso!': 1.07, 'só que não tinha absolutamente ninguém!': 1.06, 'Mas aquela coisa conseguia seguir ele por qualquer parede!': 1.08, 'o monstro já tinha chegado antes dele.': 1.05}   # VOZ=media (padrao), helio (bem fina) ou normal (narrador grave)
FORTE = {'Existe uma barreira gigantesca em volta de tudo...': 1.3, 'saiu correndo!': 2.0, 'Mas aquela coisa conseguia seguir ele por qualquer parede!': 1.2}   # frases que disputam com a perseguicao
SRC = W+'/vo/narrador'; SR = 48000; TOTAL = TP.F_TOT/TP.FPS; V = TP.VEL
# texto da frase, inicio no video, fim maximo (acelera so o necessario, entre MIN e MAX)
MIN, MAX = 1.10, 1.30
FR = [("Nesse mundo,", .08, 1.05), ("o Decorar não pode sair da cidade dele.", 1.02, 2.92), ("Existe uma barreira gigantesca em volta de tudo...", 3.04, 4.98), ("e dizem que lá fora é muito perigoso!", 5.04, 7.24),
      ("Mas ontem à noite, ele encontrou uma passagem escondida em um beco...", 7.36, 10.35), ("e decidiu descobrir o que existia do outro lado.", 10.62, 13.3),
      ("Quando ele atravessou,", 13.60, 14.72), ("encontrou outra cidade.", 14.70, 15.68), ("Ela era exatamente igual à dele...", 15.72, 17.22), ("só que não tinha absolutamente ninguém!", 17.22, 18.95),
      ("Foi então que ele viu várias marcas nas paredes.", 20.70, 22.82), ("Parecia que alguma coisa andava de cabeça para baixo.", 22.92, 25.04),
      ("E quando ele percebeu o que estava no teto...", 26.40, 28.72), ("saiu correndo!", 28.92, 29.98), ("Mas aquela coisa conseguia seguir ele por qualquer parede!", 30.35, 32.95),
      ("O Decorar achou que tinha conseguido escapar...", 37.36, 39.18), ("até encontrar uma sala cheia de câmeras.", 39.20, 41.10),
      ("Mas quando ele olhou para cima...", 43.66, 45.05), ("o monstro já tinha chegado antes dele.", 45.12, 47.08)]
if V > 1:                                                             # video acelerado: usa as pausas entre as frases para a fala nao ficar corrida demais
    JAN = [(.06, .78), (.80, 2.72), (2.76, 4.85), (4.87, 7.28), (7.34, 10.45), (10.60, 13.36), (13.45, 14.78), (14.80, 15.85), (15.88, 17.50), (17.52, 19.36), (20.62, 22.60), (22.62, 25.04), (26.40, 28.72), (28.88, 29.98), (30.30, 33.1), (37.30, 39.22), (39.24, 41.30), (43.62, 45.08), (45.12, 47.10)]
    FR = [(f, *j) for (f, *_), j in zip(FR, JAN)]
norm = lambda s: re.sub(r'\W', '', s.lower())
def alinha(wd, TX):
    """uma entrada por palavra do roteiro; palavra que a transcricao engoliu divide o tempo com a seguinte"""
    import difflib; A = [norm(x[2]) for x in wd]; B = [norm(x) for x in TX]; o = [None]*len(B)
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == 'equal' or i1-i0 == j1-j0 > 0:
            for i, j in zip(range(i0, i1), range(j0, j1)): o[j] = wd[i]
        elif j1 > j0:
            a, b = (wd[i0][0], wd[i1-1][1]) if i1 > i0 else (wd[i0-1][1]-.10 if i0 else 0, wd[i0-1][1]+.02 if i0 else .05)
            for q, j in enumerate(range(j0, j1)): o[j] = [a+(b-a)*q/(j1-j0), a+(b-a)*(q+1)/(j1-j0), '~'+TX[j]]
    return o
def main():
    w, sr = sf.read(SRC+'.wav'); wd = json.load(open(SRC+'.json')); TX = [t for f, *_ in FR for t in f.split()]; wd = alinha(wd, TX); print('divergencias:', [(a[2], b) for a, b in zip(wd, TX) if norm(a[2]) != norm(b)])
    h = int(.01*sr); e = np.sqrt(np.convolve(w**2, np.ones(h)/h, 'same')); lim = np.percentile(e, 99)*.035; out = np.zeros(int(TOTAL*SR)+SR); words = []; k = 0
    for i, (f, t0, t1) in enumerate(FR):
        t0, t1 = t0/V, t1/V
        n = len(f.split()); g = wd[k:k+n]; k += n; a, b = g[0][0], g[-1][1]; pa = wd[k-n-1][1] if k-n else 0; nx = wd[k][0] if k < len(wd) else len(w)/sr
        # limites pela energia: recua ate o silencio (ou o ponto mais baixo) entre as palavras vizinhas
        lo, hi = int(max(0, pa-.02, a-.25)*sr), int((a+.12)*sr); q = np.nonzero(e[lo:hi] > lim)[0]; ia = lo+q[0] if len(q) and e[lo] < lim else lo+int(np.argmin(e[lo:hi]))
        lo, hi = int(max(a, b-.12)*sr), int(min(nx+.05, b+.45)*sr); q = np.nonzero(e[lo:hi] > lim)[0]; m = lo+int(np.argmin(e[lo:hi])); ib = lo+q[-1] if len(q) and e[hi-1] < lim else m
        x = w[max(0, ia-int(.012*sr)):ib+int(.05*sr)]; d = len(x)/sr; tp = min(MAX*V, max(MIN*V if V == 1 else max(1.12, .92*V), d/(t1-t0))); sf.write(W+'/vo/_a.wav', x, sr); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', W+'/vo/_a.wav', '-af', (f'rubberband=tempo={tp}:pitch={VF.TIMBRE}:formant=shifted:pitchq=quality' if HELIO else f'rubberband=tempo={tp}:formant=preserved:pitchq=quality')+f',aresample={SR}', W+'/vo/_b.wav'], check=True)
        y, _ = sf.read(W+'/vo/_b.wav'); y = VF.nota(y, SR, VF.NOTA*ALTO.get(f, 1)) if HELIO else y; r = int(.006*SR); y[:r] *= np.linspace(0, 1, r); r = int(.03*SR); y[-r:] *= np.linspace(1, 0, r); y *= FORTE.get(f, 1); s = int(t0*SR); out[s:s+len(y)] += y; end = t0+len(y)/SR
        c = ia/sr-.012; [words.append((round(max(t0, t0+(p-c)/tp), 3), round(min(end, t0+(z-c)/tp), 3), t, i)) for (p, z, *_), t in zip(g, f.split())]; print('%5.2f-%5.2f (max %5.2f) x%.2f %s %s' % (t0, end, t1, tp, 'PASSA' if end > t1+.03 else '', f))
    sf.write(W+'/vo/vo.wav', out[:int(TOTAL*SR)], SR); json.dump([[round(a*V, 3), round(b*V, 3), t, i] for a, b, t, i in words], open(W+'/vo/words.json', 'w'), ensure_ascii=False)   # legendas no tempo dos quadros (24 por segundo)
if __name__ == '__main__': main()
