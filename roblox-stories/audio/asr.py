import sys,soundfile as sf
from scipy.signal import resample_poly
import numpy as np
from faster_whisper import WhisperModel
def load(f):
    a,sr=sf.read(f); a=a if a.ndim==1 else a.mean(1)
    return resample_poly(a,16000,sr).astype(np.float32)
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=2)
for f in sys.argv[1:]:
    seg,_=m.transcribe(load(f),language="pt",word_timestamps=True)
    print(f.split('/')[-1],'|',' '.join(f"{w.word.strip()}[{w.start:.2f}-{w.end:.2f}]" for s in seg for w in s.words),flush=True)
