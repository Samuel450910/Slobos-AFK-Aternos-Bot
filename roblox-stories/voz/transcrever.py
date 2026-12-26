"""avalia um candidato: palavras com tempo, probabilidade, trechos de fala, altura da voz"""
import sys, json, numpy as np, soundfile as sf, parselmouth
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=2)
for p in sys.argv[1:]:
    a, sr = sf.read(p); import scipy.signal as ss; s, _ = m.transcribe(ss.resample_poly(a, 2, 3).astype('float32') if sr == 24000 else ss.resample_poly(a, 16000, sr).astype('float32'), language='pt', word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    w = [(round(x.start, 2), round(x.end, 2), x.word.strip(), round(x.probability, 2)) for q in s for x in q.words]; json.dump(w, open(p[:-4]+'.json', 'w'), ensure_ascii=False)
    a, sr = sf.read(p); h = int(.02*sr); e = np.array([np.sqrt((a[i:i+h]**2).mean()) for i in range(0, len(a)-h, h)]); v = e > e.max()*.03; f = parselmouth.Sound(p).to_pitch(pitch_floor=60, pitch_ceiling=400).selected_array['frequency']; f = f[f > 0]
    print(p, 'dur %.1f fala %.1f | f0 mediana %.0f, 10-90%% %.0f-%.0f' % (len(a)/sr, v.sum()*.02, np.median(f), *np.percentile(f, (10, 90)))); print(' '.join(x[2] for x in w)); print('baixa prob:', [(x[2], x[0], x[3]) for x in w if x[3] < .6])
