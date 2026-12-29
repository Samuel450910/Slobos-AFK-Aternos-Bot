import soundfile as sf,numpy as np,sys; sys.path.insert(0,'../proj'); from timeline import LN,LINES; from sfx import filt
v,s=sf.read('voz.wav'); b,_=sf.read('fundo.wav'); f=lambda x:filt(x.mean(1),300,5000); v=f(v); b=f(b)
r=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
print(' '.join(f"{k}:{r(v[int(t*s):int((t+LINES[k]['dur'])*s)])-r(b[int(t*s):int((t+LINES[k]['dur'])*s)]):.0f}" for k,t in sorted(LN.items(),key=lambda q:q[1])))
