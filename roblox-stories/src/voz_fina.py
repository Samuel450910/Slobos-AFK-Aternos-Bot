"""Voz engracada (helio = bem fina; media = meio caminho ate a voz normal): sobe o timbre (boca pequena) e a nota, e exagera a melodia da fala. Mantem a duracao."""
import numpy as np, parselmouth as pm
from parselmouth.praat import call
import os
VOZ = os.environ.get('VOZ', 'media')
TIMBRE = {'helio': 1.45}.get(VOZ, 1.20)      # quanto o timbre sobe (feito no rubberband de vo_build, junto com o tempo)
NOTA = {'helio': 325}.get(VOZ, 230)         # altura media da voz em Hz (a gravacao original tem ~160)
MELODIA = {'helio': 1.40}.get(VOZ, 1.22)     # 1 = entonacao original
def nota(x, sr, alvo=NOTA, melodia=MELODIA):
    s = pm.Sound(x, sr); m = call(s, 'To Manipulation', .008, 110, 520); t = call(m, 'Extract pitch tier'); n = call(t, 'Get number of points')
    if n < 3: return x
    T = [call(t, 'Get time from index', i+1) for i in range(n)]; v = np.array([call(t, 'Get value at index', i+1) for i in range(n)]); med = np.median(v)
    call(t, 'Remove points between', 0, s.duration)
    for a, b in zip(T, v): call(t, 'Add point', a, float(np.clip(alvo*(b/med)**melodia, alvo*.52, alvo*2.15)))
    call([t, m], 'Replace pitch tier'); y = call(m, 'Get resynthesis (overlap-add)').values[0]; return np.pad(y, (0, max(0, len(x)-len(y))))[:len(x)]
