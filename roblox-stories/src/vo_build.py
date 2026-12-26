"""Monta a narracao na linha do tempo do video; gera palavras (legendas) e visemas (lip sync, 24 fps)."""
import os, json, re, subprocess, numpy as np, soundfile as sf, scipy.signal as ss
W = os.environ['RB_WORK']; SRC = W+'/vo/full11'; TEMPO = 1.06; TOTAL = 72.8; SR = 48000
#  inicio/fim na gravacao, inicio no video
PH = [(.43,1.66,.25),(2.35,5.23,1.62),(6.24,9.77,4.65),(10.52,13.11,8.22),
      (14.2,15.26,11.2),(15.78,18.99,12.4),(20.07,22.92,16.2),
      (24.25,25.25,20.3),(25.59,27.07,21.45),(27.82,29.72,23.6),(30.09,32.52,25.75),
      (33.35,36.3,31.4),(37.53,40.66,34.9),
      (41.88,43.92,41.55),(44.34,45.41,43.75),(46.62,49.51,47.2),
      (50.46,52.15,56.1),(52.74,55.01,58.15),(56.4,57.66,65.3),(58.48,60.56,67.48)]
TXT = """Nesse mundo, eu não posso sair da minha cidade. Existe uma barreira gigantesca ao nosso redor... e dizem que tudo lá fora é perigoso.
Mas ontem à noite, encontrei uma passagem escondida em um beco. E decidi descobrir o que existia do outro lado.
Quando atravessei, encontrei outra cidade. Era exatamente igual à minha... mas não havia absolutamente ninguém.
Foi então que percebi algumas marcas nas paredes. Parecia que alguma coisa estava andando de cabeça para baixo.
Quando percebi o que estava acima de mim... comecei a correr! Mas aquela coisa conseguia me seguir até pelo teto!
Eu achei que tinha conseguido escapar... até encontrar uma sala cheia de câmeras.
Mas quando olhei para cima... percebi que ele tinha chegado antes de mim.""".split()
def main():
    w, sr = sf.read(SRC+'.wav'); out = np.zeros(int(TOTAL*SR)); wd = json.load(open(SRC+'.json')); ph = json.load(open(SRC+'.pho.json'))
    assert len(wd) == len(TXT), (len(wd), len(TXT)); norm = lambda s: re.sub(r'\W', '', s.lower()); words = []; phs = []
    bad = [(a[2], b) for a, b in zip(wd, TXT) if norm(a[2]) != norm(b)]; print('palavras divergentes da transcricao:', bad)
    for i, (a, b, t0) in enumerate(PH):
        x = w[int((a-.06)*sr):int((b+.10)*sr)]; sf.write(W+'/vo/_a.wav', x, sr)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', W+'/vo/_a.wav', '-af', f'rubberband=tempo={TEMPO}:formant=preserved:pitchq=quality,aresample={SR}:resampler=soxr', '-ar', str(SR), W+'/vo/_b.wav'] if i == -1 else ['ffmpeg', '-y', '-v', 'error', '-i', W+'/vo/_a.wav', '-af', f'rubberband=tempo={TEMPO}:formant=preserved:pitchq=quality,aresample={SR}', '-ar', str(SR), W+'/vo/_b.wav'], check=True)
        y, _ = sf.read(W+'/vo/_b.wav'); n = int(.02*SR); y[:n] *= np.linspace(0, 1, n); m = int(.07*SR); y[-m:] *= np.linspace(1, 0, m)
        s = int((t0-.06/TEMPO)*SR); s = max(0, s); out[s:s+len(y)] += y; mp = lambda t: t0+(t-a)/TEMPO
        for (p, q, _), tx in zip(wd, TXT):
            c = (p+q)/2
            if a-.12 <= c < b+.12: words.append((round(max(t0, mp(max(a, p))), 3), round(mp(min(b, q)), 3), tx, i))
        phs += [(mp(t), k) for t, k in ph if a-.05 <= t <= b+.1]
    assert len(words) == len(TXT), len(words)
    for a, b in zip(words, words[1:]): assert b[0] >= a[0], (a, b)
    sf.write(W+'/vo/vo.wav', out, SR); json.dump(words, open(W+'/vo/words.json', 'w'), ensure_ascii=False)
    V = {}                                                             # (abertura, largura)
    for ks, v in (('a ɐ ɐ̃ aʊ aɪ ɐ̃ʊ̃', (1., .55)), ('e ɛ eɪ', (.62, .9)), ('i ɨ', (.36, 1.)), ('o ɔ oɪ', (.68, .22)), ('u ʊ ũ w', (.38, .05)), ('m p b', (0, .5)), ('f v', (.12, .5)), ('s z ʃ ʒ', (.22, .8)), ('t d n l ɲ ɾ ɹ', (.28, .6)), ('k ɡ ʁ x ŋ j', (.34, .5))):
        for k in ks.split(): V[k] = v
    n = int(TOTAL*24)+1; O = np.zeros(n*4); D = np.full(n*4, .5); phs.sort()
    for (t, k), nx in zip(phs, phs[1:]+[(TOTAL, '')]): v = V.get(k, (.3, .5)); i0 = int(t*96); i1 = int(min(nx[0], t+.16)*96)+1; O[i0:i1] = v[0]; D[i0:i1] = v[1]
    env = np.sqrt(np.maximum(0, ss.fftconvolve(out**2, np.ones(int(.05*SR))/(.05*SR), 'same')))[np.minimum((np.arange(n*4)/96*SR).astype(int), len(out)-1)]; O *= np.clip(env/.05, 0, 1)
    g = np.exp(-.5*(np.arange(-8, 9)/2.4)**2); g /= g.sum(); O, D = np.convolve(O, g, 'same'), np.convolve(D, g, 'same')
    np.save(W+'/vo/vis.npy', np.stack([O[::4], D[::4]], 1)); print('fala ate', words[-1], 'max visema', O.max())
if __name__ == '__main__': main()
