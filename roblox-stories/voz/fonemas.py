import sys,torch,numpy as np,soundfile as sf,glob,os,json
import scipy.signal as ss
torch.set_num_threads(2)
from transformers import Wav2Vec2ForCTC
d=glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--facebook--wav2vec2-lv-60-espeak-cv-ft/snapshots/*'))[0]
v={i:k for k,i in json.load(open(d+'/vocab.json')).items()}
m=Wav2Vec2ForCTC.from_pretrained(d); m.eval()
for p in sys.argv[1:]:
    w,sr=sf.read(p); x=ss.resample_poly(w,16000,sr).astype('float32'); out=[]
    N=16000*15
    for o in range(0,len(x),N):
        c=x[o:o+N]
        if len(c)<800: continue
        c=(c-c.mean())/(c.std()+1e-7)
        with torch.no_grad(): l=m(torch.tensor(c)[None]).logits[0].argmax(-1).numpy()
        pr=-1
        for i,k in enumerate(l):
            if k!=pr and v[k] not in('<pad>','<s>','</s>','<unk>'): out.append((round(o/16000+i*.02,2),v[k]))
            pr=k
    json.dump(out,open(p[:-4]+'.pho.json','w'),ensure_ascii=False); print(p,' '.join(k for _,k in out))
