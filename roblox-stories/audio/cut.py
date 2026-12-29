import soundfile as sf,numpy as np,subprocess,json,os
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
B='/tmp/claude-0/s/214345447216/scratchpad/audio/'; os.makedirs(B+'fin',exist_ok=True)
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4)
def words(a,sr):
    seg,_=m.transcribe(resample_poly(a,16000,sr).astype(np.float32),language='pt',word_timestamps=True,initial_prompt="Decorar, desobedecesse, atchim, levanta"); return [(w.word.strip(),w.start,w.end) for s in seg for w in s.words]
def squeeze(a,sr,maxgap=.16,th=.012):
    h=int(sr*.01); e=np.array([np.sqrt((a[i:i+h]**2).mean()) for i in range(0,len(a)-h,h)]); e=np.convolve(e,np.ones(5)/5,'same'); q=e<th; out=[];i=0;n=len(e); cut=0
    while i<n:
        j=i
        while j<n and q[j]==q[i]: j+=1
        seg=a[i*h:j*h]
        if q[i] and (j-i)*.01>maxgap:
            k=int(maxgap*sr/2); 
            if i==0: seg=seg[-int(.03*sr):]
            elif j>=n: seg=seg[:int(.10*sr)]
            else: x=seg[:k].copy(); y=seg[-k:].copy(); f=min(k,240); x[-f:]*=np.linspace(1,0,f); y[:f]*=np.linspace(0,1,f); seg=np.concatenate([x,y])
        out.append(seg); i=j
    return np.concatenate(out)
def fx(a,sr,name,tempo=1.0,pitch=0,peak=.85):
    sf.write(B+'_t.wav',a,sr)
    if tempo!=1 or pitch: subprocess.run(['rubberband','-q','--fine','-T',str(tempo),'-p',str(pitch),'--formant',B+'_t.wav',B+'_u.wav'],check=True); a,sr=sf.read(B+'_u.wav')
    a=a/abs(a).max()*peak; sf.write(B+f'fin/{name}.wav',a,sr); return len(a)/sr
a,sr=sf.read(B+'raw/narr_3.wav'); W=words(a,sr); print(' '.join(w for w,_,_ in W))
def find(prefix,k0=0):
    p=prefix.lower().split()
    for i in range(k0,len(W)):
        if all(W[i+j][0].lower().strip('.,!?…')==p[j] for j in range(len(p)) if i+j<len(W)): return i
    raise Exception(prefix)
S={'n1':'nessa escola','n2a':'na primeira','n2b':'mas o amigo','n3a':'na segunda','n3b':'e o amigo','n4a':'na terceira','n4b':'mas ele começou','n5':'mas na última','n6':'naquele momento'}
idx=[(k,find(v)) for k,v in S.items()]; D={}
for q,(k,i) in enumerate(idx):
    e=idx[q+1][1]-1 if q+1<len(idx) else len(W)-1; s0=W[i][1]; e0=W[e][2]; nx=W[e+1][1] if e+1<len(W) else len(a)/sr
    lo=max(0,s0-.12 if i==0 else max(W[i-1][2]+.05,s0-.25)); hi=min(nx-.02,e0+.25)
    D[k]=fx(squeeze(a[int(lo*sr):int(hi*sr)],sr),sr,k,1.16)
for k,f,t,p in(('a1','amigo1_1',1.12,0),('a2','amigo2_2',1.15,0),('a4','amigo3_3',1.0,0),('d3','dec1_4',1.0,-2.5),('d4','dec2_1',1.05,-2.5),('p5','prof2_1',.95,0),('p6','prof3_1',1.05,-1)):
    x,r=sf.read(B+f'raw/{f}.wav'); D[k]=fx(squeeze(x,r,.30 if k in('p6','a2') else .2),r,k,t,p)
import re
best=None
for s in(1,2,3):
    f=B+f'raw/prof1_{s}.wav'
    if os.path.exists(f):
        x,r=sf.read(f); X=np.abs(np.fft.rfft(x))**2; fr=np.fft.rfftfreq(len(x),1/r); lowr=X[(fr>60)&(fr<180)].sum()/X[(fr>180)&(fr<4000)].sum(); w=' '.join(q[0] for q in words(x,r)); print('prof1',s,round(lowr,3),w,round(len(x)/r,2))
        if 'sil' in w.lower() and (best is None or lowr>best[0]): best=(lowr,s)
x,r=sf.read(B+f'raw/prof1_{best[1]}.wav'); D['p1']=fx(squeeze(x,r,.2),r,'p1',1.0,-2 if best[0]<.1 else 0)
out={}
for k in D:
    x,r=sf.read(B+f'fin/{k}.wav'); w=words(x,r); out[k]=dict(dur=round(len(x)/r,3),words=w); print(k,out[k]['dur'],' '.join(f'{q[0]}[{q[1]:.2f}]' for q in w))
json.dump(out,open(B+'lines.json','w'),ensure_ascii=False)
