import sys; sys.path.insert(0,'../proj')
import numpy as np,soundfile as sf,json,subprocess
from scipy.signal import resample_poly
from sfx import *; import sfx as X
from timeline import SH,LINES,LN
S0=dict(SH); D=61.0; N=int(D*SR)
mus=np.zeros((N,2)); fx=np.zeros((N,2)); vo=np.zeros((N,2)); amb=np.zeros((N,2)); room=np.zeros((N,2)); hall=np.zeros((N,2))
db=lambda v:10**(v/20)
def put(bus,x,t,g=0,pan=0,send=None,sg=-12):
    """pan -1..1 ; g em dB"""
    i=int(t*SR); 
    if x.ndim==1:
        p=np.asarray(pan,float) if np.ndim(pan) else pan; a=(p+1)*np.pi/4; x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
    if i<0: x=x[-i:]; i=0
    x=x[:max(0,N-i)]; bus[i:i+len(x)]+=x*db(g)
    if send is not None: send[i:i+len(x)]+=x*db(g+sg)
ln=lambda n,a,b: np.linspace(a,b,n)
# ------------------------------------------------ vozes
def voice(k): a,s=sf.read(f'../audio/fin/{k}.wav'); return resample_poly(a,2,1) if s==24000 else a
def comp(x,th=-20,ra=3.0,mk=5,at=.004,re=.09):
    e=np.abs(x); 
    from scipy.ndimage import maximum_filter1d
    e=maximum_filter1d(e,int(.012*SR)); a=np.exp(-1/(re*SR)); e=np.maximum(e,lfilter([1-a],[1,-a],e)); L=20*np.log10(e+1e-6); g=-np.maximum(0,L-th)*(1-1/ra); g=lfilter([1-np.exp(-1/(at*SR))],[1,-np.exp(-1/(at*SR))],g); return x*db(g+mk)
def eq(x,kind):
    x=filt(x,75); pres=filt(x,2600,5200,1); low=filt(x,110,220,1)
    if kind=='n': return x+.30*pres+.12*low
    if kind=='p': return x+.15*pres+.35*low
    return x+.2*pres
for k,t in LN.items():
    v=voice(k); kind='n' if k[0]=='n' else('p' if k[0]=='p' else 'c'); v=comp(eq(v,kind)); r=np.sqrt((v[np.abs(v)>.02]**2).mean()); v=v/r*db(-15.8); 
    g={'n':0,'p':-.5,'c':-1.0}[kind]
    if k=='a2': i=int(2.02*SR); v[:i]*=db(-2); v[i:]*=db(3)
    if k=='a4': g=-3
    if k=='d3': g=1.5
    pan={'a1':.22,'a2':.12,'a4':.25,'d3':-.18,'d4':-.2}.get(k,0)
    if kind=='n': put(vo,v,t,g)
    elif k in('p5','p6'): put(vo,v,t,g+1,0,hall,-9)
    else: put(vo,v,t,g,pan,room,-13)
env=np.abs(vo).max(1); a=np.exp(-1/(.16*SR)); env=np.maximum(lfilter([1-a],[1,-a],env)*3,0); a=np.exp(-1/(.04*SR)); env=lfilter([1-a],[1,-a],env); duck=np.clip(env/.16,0,1)
# ------------------------------------------------ musica
def M(n,t,g,a=0,b=None,fo=.02,fi=.005):
    x,_=sf.read(n+'.wav'); x=x[:int((b-t)*SR)] if b else x; x=x/np.sqrt((x**2).mean())*db(-20); x=np.stack([fade(x[:,0],fi,fo),fade(x[:,1],fi,fo)],1); put(mus,x,t,g)
M('mA',.30,0,b=7.85,fo=.03); M('mB',8.62,0,b=14.06,fo=.01); M('mC',19.34,-.5,b=25.80,fo=.02); M('mD',28.2,1.5,b=37.41,fo=.01)
M('mE',38.75,-.5,b=50.36,fo=.004,fi=.3); M('mF',54.45,-2.5,b=60,fo=.3)
# ------------------------------------------------ efeitos
W=lambda t,g=-12,d=.42,f0=300,f1=2600,pk=.6,p0=-.5,p1=.5: put(fx,(lambda w:w)(whoosh(d,f0,f1,pk)),t-d*pk,g,ln(int(d*SR),p0,p1))
# s1 - porta explode, aluno voa
put(fx,boom(1.0,150,42,.9),.17,-5,0,hall,-14); put(fx,switch(),.18,-7,-.2); put(fx,splash()[:0] if False else fade(filt(nz(.5),400,6000)*np.exp(-T(.5)*9)*.5),.2,-10); W(1.0,-7,1.3,250,2300,.62,.1,-.9)
def scream():
    a=voice('a2')[int(.02*SR):int(.50*SR)]; sf.write('_a.wav',a,SR); subprocess.run(['rubberband','-q','--fine','-T','.36','-p','3','--formant','_a.wav','_b.wav'],check=True); y,_=sf.read('_b.wav'); n=len(y); u=np.linspace(0,1,n); f=1.12-.42*u**1.3; idx=np.cumsum(f); idx=idx[idx<n-2]; y=np.interp(idx,np.arange(n),y); y*=(np.linspace(1,.12,len(y)))*(1+.25*np.sin(2*np.pi*11*np.arange(len(y))/SR)); return fade(nrm(y),.01,.2)
s=scream(); put(fx,s,.26,-16,ln(len(s),0,-.8),hall,-6)
put(fx,slide(.95,900,2300),.35,-24,ln(int(.95*SR),.1,-.8))
put(amb,birds(7.6),.6,-29,.3); put(amb,filt(nz(7.85),200,900)*.12,0,-24)
for i,t in enumerate(np.arange(1.95,3.3,.31)): put(fx,step(1),t,-17,(-.25,.2)[i%2])
W(3.3,-17,.3); put(fx,boing(.4,190),4.45,-20,-.3); put(fx,slap(),6.95,-19,.3)
# sinal da escola
b=bell(1.7,.80); put(fx,b,7.85,-7.5,.05,hall,-10); W(8.6,-12,.35,400,3600)
# s2 - sala do silencio
put(fx,tap(),9.53,-10,-.2,room,-6); put(fx,tap(),10.45,-10,-.2,room,-6); W(10.95,-11,.3,300,3000); put(fx,tap(),10.99,-7,0,room,-5); put(fx,boom(.6,130,55,.2),10.99,-13)
put(fx,creak(.5,60,1.4),12.1,-27,.2); 
hit=14.07; put(fx,riser(.75,300,2600),hit-.77,-21); put(fx,boom(1.3,170,38,1.0),hit,-3,0,hall,-9); put(fx,splash(),hit+.02,-9,.1); put(fx,paper(1.25),hit+.06,-11,-.1,room,-10); put(fx,slap(),hit+.01,-10,.2); put(fx,switch(),hit+.34,-13,.3)
for i,(t,g) in enumerate(((15.32,-17),(15.52,-16),(15.72,-15),(15.95,-15),(16.18,-16))): put(fx,creak(.24+.04*(i%3),82+13*(i*2%5),1.45),t,g,(-.6,.5,-.2,.7,0)[i],room,-8)
put(amb,drone(2.9,43.6),15.2,-23); put(fx,ting(),17.63,-19,.1,hall,-8); W(17.6,-22,.8,120,700)
W(18.12,-10,.26,400,3400); put(fx,boing(.45,130),18.12,-12,0); put(fx,boom(.5,150,60,.3),18.14,-10); W(18.68,-11,.24,500,4000); put(fx,boom(.6,160,48,.3),18.68,-8); put(fx,slide(.42,700,1700),18.70,-20)
# s3 - sala sem sentar
W(19.3,-10,.4,300,3000)
for i,t in enumerate(np.arange(19.42,24.1,1/2.3)): put(fx,step(1.4),t,-15,float(np.clip(-.7+1.5*((t-19.3)/2.2 if t<21.5 else (t-21.5)/2.7),-.8,.8)),room,-7)
put(fx,creak(.45,120,.7),23.1,-19,.2,room,-8); put(fx,slide(1.1,900,360,.03),23.05,-27,.2)
W(24.2,-15,.24,500,3800); put(fx,slap(),24.38,-13,0,room,-9); put(fx,boing(.4,200),24.72,-21,.2); W(24.90,-15,.26,500,4200); put(fx,slap(),25.0,-14,.1,room,-9); put(fx,switch(),25.04,-14,.2)
def A(n): x,_=sf.read(n+'.wav'); return x/abs(x).max()
put(fx,A('stA'),25.99,-6.5,0,hall,-13); put(amb,drone(1.9,41.2),26.2,-17); W(27.30,-7,.3,400,4200); put(fx,A('stB'),27.29,-9,0,hall,-11); put(fx,boom(.9,150,40,.3),27.31,-7)
for i in range(6): put(fx,crack(),27.55+i*.085,-27,.1*(-1)**i)
# s4 - danca
W(28.2,-9,.4,300,3200)
W(30.0,-19,.3); W(31.6,-17,.3)
W(32.42,-13,.5,250,2500,.5,.7,-.7); put(fx,slide(.42,500,1500),32.2,-21); put(fx,boing(.35,170),32.7,-17); 
for i in range(4): W(33.3+i*.27,-21,.24,500,2600,.5,-.6*(-1)**i,.6*(-1)**i)
for i in range(5): put(fx,creak(.12,420,1.5),33.3+i*.2,-25,.2)
put(fx,slide(.5,1300,380),34.12,-15,-.2)
put(fx,slap(),35.93,-9,-.1); put(fx,slap(),36.55,-10,-.1); 
put(fx,scratch(.46),37.36,-7); 
for t in(37.40,37.47,37.55): put(fx,buzz(.09),t,-19,.3)
put(fx,switch(),37.62,-6,0,hall,-6); put(fx,boom(1.3,95,34,.2),37.63,-6,0,hall,-10); put(amb,drone(1.25,38.9),37.62,-12); put(fx,riser(.72,150,1600),38.02,-17)
# s5 - corredor e ultima sala
put(fx,boom(1.8,85,32,.5),38.75,-7,0,hall,-3); put(amb,drone(11.6,36.7),38.75,-18)
for i,t in enumerate(np.arange(39.05,41.3,1/1.44)): put(fx,step(1.1),t,-13,(-.15,.15)[i%2],hall,-4)
for t in(38.78,39.32,40.05,40.55,41.02): put(fx,buzz(.11),t,-25,.4,hall,-8)
put(fx,creak(.95,48,1.9),41.0,-15,.4,hall,-6)
for i,t in enumerate(np.arange(42.2,43.55,.555)): put(fx,step(.8),t,-18,(.5,.3)[i%2],hall,-5)
for i,t in enumerate(np.arange(43.75,45.4,.476)): put(fx,step(.8),t,-15,(-.1,.1)[i%2],hall,-5)
t=43.7; bpm=72
while t<50.2: put(fx,heart(),t,-15+min(6,(t-43.7)*.95),0); t+=60/bpm; bpm+=5.5
for i in range(6): put(fx,crack(),47.7+i*.09,-29,.15*(-1)**i)
for i in range(9): tt=48.6+.10+1.4*(.08+.86*(i+.5)/9); put(fx,crack(),tt,-12+i*.4,.1,hall,-9); put(fx,creak(.13,58+6*i,1.3),tt-.02,-17,-.1,hall,-9)
put(fx,riser(1.62,120,4200),48.74,-10)
# s6 - 50.36: silencio total ate 50.90
z0,z1=int(50.36*SR),int(50.90*SR)
put(fx,boom(1.3,80,30,.5),50.91,-5,0,hall,-6); put(fx,buzz(.14),50.95,-13,-.5); put(fx,buzz(.10),51.13,-15,-.5); put(amb,drone(3.55,34.6),50.93,-18)
for t,n in((52.3,1480),(53.05,1760)): put(fx,ting()*0+fade(np.sin(2*np.pi*n/2*T(1.0))*np.exp(-T(1.0)*5)),t,-31,.4,hall,-3)
put(fx,riser(.46,200,5200),53.99,-9); W(54.42,-10,.4,300,3600,.9)
put(fx,boom(1.6,120,32,.6),54.45,-4,0,hall,-8); W(55.98,-9,.36,400,3800,.6,.6,-.6); put(fx,boom(1.2,140,40,.3),56.07,-6,0,hall,-8)
put(amb,crickets(2.2),56.6,-40,.3); put(amb,filt(nz(3.0),150,600)*.2,56.6,-27)
for i in range(10): put(fx,switch(.5),57.05+.95*i/10,-14+.3*i,(-.8,.8)[i%2]*(1-i/12),hall,-7)
put(fx,switch(1.2),58.05,-6,0,hall,-6); put(fx,boom(1.0,90,36,.2),58.06,-11,0,hall,-8)
put(fx,switch(1.2),58.65,-3,0,hall,-5); put(fx,boom(2.2,120,28,.6),58.66,-2,0,hall,-6)
# ------------------------------------------------ mix
cut=np.ones(N); cut[z0:z1]=0; k=int(.004*SR); cut=np.convolve(np.pad(cut,k,mode='edge'),np.ones(k)/k,'same')[k:-k][:N]
wet=rev(room,ir(.45,6500,.008))[:N]*.5+rev(hall,ir(1.9,4200,.02))[:N]*.55
g=np.interp(np.arange(N)/SR,[0,1.9,2.0,60],[1]*4)
out=mus*db(-3.0)*(1-.66*duck)[:,None]+(fx*db(1.5)+wet[:N])*(1-.42*duck)[:,None]+amb*(1-.5*duck)[:,None]
dip=np.interp(np.arange(N)/SR,[24.1,24.2,25.6,25.75],[1,.6,.6,1]); out*=dip[:,None]
fxs=(fx*db(1.5)+wet[:N])*(1-.28*duck)[:,None]+amb*(1-.4*duck)[:,None]; fxs*=dip[:,None]; sf.write('fxstem.wav',fxs[:int(60.6*SR)]*.7,SR,subtype='FLOAT'); sf.write('vozstem.wav',vo[:int(60.6*SR)]*.7,SR,subtype='FLOAT')
out*=cut[:,None]; vo_w=vo*1.0
mix=out+vo_w; sf.write('voz.wav',vo,SR); sf.write('fundo.wav',out,SR)
f=np.ones(N); a0,b0=int(59.55*SR),int(59.8*SR); f[a0:b0]=np.linspace(1,0,b0-a0); f[b0:]=0; mix*=f[:,None]; mix=mix[:int(59.8*SR)]
sf.write('mix_raw.wav',mix,SR); print('pico',abs(mix).max())
