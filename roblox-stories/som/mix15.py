# versao 1,5x com a musica enviada pelo usuario (velocidade original da musica)
import numpy as np,soundfile as sf,subprocess
from scipy.signal import lfilter
SR=48000; K=1.5; D=59.9/K; N=int(round(D*SR)); db=lambda v:10**(v/20)
def L(f):
    a,_=sf.read(f); a=a if a.ndim>1 else np.stack([a,a],1); return np.pad(a,((0,max(0,N-len(a))),(0,0)))[:N]/.7 if 'stem' not in f and 'user' not in f else np.pad(a,((0,max(0,N-len(a))),(0,0)))[:N]
from sfx import switch
vo=L('voz15.wav'); fx=L('fx15.wav'); m,_=sf.read('user_music.wav')
t=np.arange(N)/SR; T=lambda s:s/K
ck=switch(.8)*db(-17); i=int(T(59.55)*SR); fx[i:i+len(ck)]+=ck[:max(0,N-i),None][:len(fx[i:i+len(ck)])]
mu=np.zeros((N,2)); o=int(.083*SR); q=min(N-o,len(m)); mu[o:o+q]=m[:q]
# nivel: a faixa sobe 5 dB em 25,75 s; aqui ela fica estavel e respeita as cenas
A=lambda pts: np.interp(t,[p[0] for p in pts],[db(p[1]) for p in pts])
g=A([(0,0),(T(25.75),0),(T(25.80),-9),(T(27.9),-9),(T(28.2),0),(T(37.36),0),(T(37.42),-16),(T(38.6),-16),(T(38.75),-3.5),(T(50.36)-.004,-3.5),(T(50.36),-120),(T(54.45),-120),(T(54.45)+.35,-7),(T(58.6),-6),(T(58.66),-10),(D-.45,-13),(D-.02,-60),(D,-120)])
mu*=g[:,None]*db(-3.5)
e=np.abs(vo).max(1); a=np.exp(-1/(.12*SR)); e=lfilter([1-a],[1,-a],e)*3; a=np.exp(-1/(.03*SR)); e=lfilter([1-a],[1,-a],e); dk=np.clip(e/.16,0,1)
z0,z1=int(T(50.36)*SR),int(T(50.88)*SR); cut=np.ones(N); cut[z0:z1]=0; k=int(.004*SR); cut=np.convolve(np.pad(cut,k,mode='edge'),np.ones(k)/k,'same')[k:-k][:N]
bg=(mu*(1-.70*dk)[:,None]+fx*db(-1.0)*(1-.35*dk)[:,None])*cut[:,None]
mix=vo+bg; f=np.ones(N); n=int(.30*SR); f[-n:]=np.linspace(1,0,n)**1.5; mix*=f[:,None]
sf.write('v.wav',vo,SR); sf.write('b.wav',bg,SR); sf.write('mu.wav',mu*(1-.70*dk)[:,None],SR); sf.write('mix15_raw.wav',mix*.7,SR,subtype='FLOAT'); print('pico',abs(mix).max(),len(mix)/SR)
import sys; sys.path.insert(0,'../proj'); from timeline import LN,LINES; from sfx import filt
F=lambda x:filt(x.mean(1),300,5000); r=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); V,B=F(vo),F(bg)
print(' '.join(f"{k}:{r(V[int(T(s)*SR):int(T(s+LINES[k]['dur'])*SR)])-r(B[int(T(s)*SR):int(T(s+LINES[k]['dur'])*SR)]):.0f}" for k,s in sorted(LN.items(),key=lambda q:q[1])),'silencio',round(r(bg[z0+500:z1-500]+vo[z0+500:z1-500]),0))
M=mu.mean(1); print('musica rms por 2s',[round(r(M[i*SR:(i+2)*SR])) for i in range(0,39,2)])
