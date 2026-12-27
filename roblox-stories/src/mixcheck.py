"""niveis por plano: voz, musica embaixo da voz e livre, ambiente e efeitos (dB), so para conferencia"""
import os, numpy as np, soundfile as sf, tempo as TP
W = os.environ['RB_WORK']; X = {k: sf.read(f'{W}/vo/stem_{k}.wav')[0] for k in ('voz', 'mus', 'sfx', 'amb')}; db = lambda v: 20*np.log10(v+1e-6); SR = 48000
V = np.abs(X['voz']).max(1); E_ = np.sqrt(np.convolve(V**2, np.ones(4800)/4800, 'same')) > .03; r = lambda x: db(np.sqrt((x**2).mean())) if len(x) > 2000 else -99
for n, (_, _, a, b) in TP.TL.items():
    i, j = int(a/TP.FPS*SR), int(b/TP.FPS*SR); q = E_[i:j]; f = {k: v[i:j] for k, v in X.items()}
    print('%s voz %4.0f | mus com voz %4.0f livre %4.0f | amb %4.0f | sfx med %4.0f pico %4.0f' % (n, r(f['voz'][q]), r(f['mus'][q]), r(f['mus'][~q]), r(f['amb']), r(f['sfx']), db(np.abs(f['sfx']).max())))
