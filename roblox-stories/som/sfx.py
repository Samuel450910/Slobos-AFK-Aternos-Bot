import numpy as np
from scipy.signal import butter,sosfilt,lfilter,fftconvolve
SR=48000; rng=np.random.default_rng(4)
T=lambda d: np.arange(int(d*SR))/SR
def nz(d): return rng.standard_normal(int(d*SR))
def filt(x,lo=None,hi=None,o=2):
    if lo and hi: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,hi,'low',fs=SR,output='sos')
    return sosfilt(s,x)
def nrm(x,p=1): return x/(abs(x).max()+1e-9)*p
def svf(x,fc,q=1.5,mode='b'):
    """filtro variavel no tempo (Chamberlin)"""
    lo=bp=0.; out=np.empty_like(x); f=2*np.sin(np.pi*np.minimum(fc,SR/7)/SR); d=1/q
    for i in range(len(x)):
        lo+=f[i]*bp; hi=x[i]-lo-d*bp; bp+=f[i]*hi; out[i]=bp if mode=='b' else lo
    return out
def fade(x,a=.003,b=.02):
    x=x.copy(); n=min(int(a*SR),len(x)//2); m=min(int(b*SR),len(x)//2); x[:n]*=np.linspace(0,1,n); x[-m:]*=np.linspace(1,0,m); return x
def whoosh(d=.45,f0=300,f1=2600,pk=.6,q=1.2):
    t=T(d)/d; e=np.where(t<pk,(t/pk)**2,((1-t)/(1-pk))**1.6); fc=f0+(f1-f0)*np.sin(np.pi*np.clip(t/(2*pk),0,1)); return nrm(svf(nz(d)[:len(t)],fc,q)*e)
def boom(d=1.1,f0=110,f1=38,noise=.35):
    t=T(d); f=f1+(f0-f1)*np.exp(-t*16); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4.2); return fade(nrm(np.tanh(2.0*x)+noise*filt(nz(d)[:len(t)],hi=900)*np.exp(-t*22)))
def bell(d=1.6,ring=.78):
    t=T(d); o=np.zeros(len(t)); P=[(1,1),(1.51,.6),(2.0,.7),(2.74,.6),(3.01,.4),(4.1,.35),(5.43,.25),(6.8,.18)]; hits=np.arange(0,ring,1/26.)
    for h in hits:
        i=int(h*SR); u=t[:len(t)-i]
        for k,a in P: o[i:]+=a*np.sin(2*np.pi*980*k*u+k)*np.exp(-u*(3.2+1.3*k))*.5
        o[i:]+=filt(rng.standard_normal(len(u)),2500)*np.exp(-u*420)*.8
    return fade(nrm(np.tanh(o*.35)))
def step(hard=1.,seed=0):
    d=.16; t=T(d); x=np.sin(2*np.pi*(90+40*np.exp(-t*60))*t)*np.exp(-t*38)*.8+filt(nz(d)[:len(t)],500,3200)*np.exp(-t*85)*.55*hard+np.roll(filt(nz(d)[:len(t)],1500,6000)*np.exp(-t*120),int(.028*SR))*.25*hard; return fade(nrm(x))
def tap():
    d=.14; t=T(d); return fade(nrm(sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,a,k in((620,1,55),(1480,.6,80),(2900,.3,120)))+filt(nz(d)[:len(t)],1800)*np.exp(-t*260)*.7))
def ting():
    d=1.0; t=T(d); return fade(nrm(sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,a,k in((3520,1,6),(5290,.5,8),(7040,.35,11)))),.001)
def creak(d=.28,f=95,up=1.5):
    t=T(d); fr=f*(1+(up-1)*t/d)*(1+.05*np.sin(2*np.pi*13*t)); ph=np.cumsum(fr)/SR; p=np.diff(np.floor(ph),prepend=0)*rng.uniform(.4,1,len(t)); y=sum(g*lfilter([1],[1,-2*r*np.cos(2*np.pi*ff/SR),r*r],p) for ff,r,g in((740,.992,1),(1370,.990,.8),(2450,.985,.5))); return fade(nrm(y)*np.sin(np.pi*np.clip(t/d,0,1))**.5)
def crack():
    d=.09; t=T(d); x=np.zeros(len(t))
    for k in range(3): i=int(rng.uniform(0,.03)*SR); n=len(t)-i; x[i:]+=filt(nz(d)[:n],900,5200)*np.exp(-t[:n]*rng.uniform(150,320))*rng.uniform(.5,1)
    return fade(nrm(x))
def slide(d=.6,f0=1500,f1=420,vib=0):
    t=T(d); u=t/d; f=f0*(f1/f0)**u*(1+vib*np.sin(2*np.pi*9*t)); ph=2*np.pi*np.cumsum(f)/SR; return fade(nrm(np.sin(ph)+.18*np.sin(2*ph)+.05*filt(nz(d)[:len(t)],2000)),.02,.05)*(.75+.25*np.sin(np.pi*u))
def boing(d=.5,f=150):
    t=T(d); fr=f*(1+.9*np.exp(-t*7)*np.sin(2*np.pi*(15*t))+.6*t/d); ph=2*np.pi*np.cumsum(fr)/SR; return fade(nrm((np.sin(ph)+.5*np.sin(2*ph)+.3*np.sin(3*ph))*np.exp(-t*5.5)))
def scratch(d=.42):
    t=T(d); u=t/d; f=np.where(u<.35,300+3800*u,np.where(u<.6,1700-2200*(u-.35),1600*np.exp(-(u-.6)*7)+80)); x=svf(nz(d)[:len(t)],f,6)+.4*np.sin(2*np.pi*np.cumsum(f*.35)/SR); return fade(nrm(np.tanh(1.5*x)*(1-u)**.4))
def slap():
    d=.13; t=T(d); return fade(nrm(filt(nz(d)[:len(t)],700,5200)*np.exp(-t*70)+.7*np.sin(2*np.pi*170*t)*np.exp(-t*50)),.0005)
def paper(d=1.0):
    x=np.zeros(int(d*SR))
    for k in range(26):
        i=int(rng.uniform(0,d*.8)*SR); m=int(rng.uniform(.03,.09)*SR); m=min(m,len(x)-i); x[i:i+m]+=filt(nz(.1)[:m],2200,9000)*np.hanning(m)*rng.uniform(.3,1)*(1-i/len(x))
    return nrm(x)
def splash():
    d=.5; t=T(d); x=filt(nz(d)[:len(t)],1200,7000)*np.exp(-t*13)
    for k in range(9): i=int(rng.uniform(.03,.32)*SR); n=min(int(.05*SR),len(t)-i); u=t[:n]; f=rng.uniform(700,1500); x[i:i+n]+=.9*np.sin(2*np.pi*(f+f*8*u)*u)*np.exp(-u*70)
    return fade(nrm(x))
def switch(low=1.):
    d=.32; t=T(d); return fade(nrm(filt(nz(d)[:len(t)],1200,5000)*np.exp(-t*210)+.9*low*np.sin(2*np.pi*(68+30*np.exp(-t*50))*t)*np.exp(-t*17)+.35*np.sin(2*np.pi*430*t)*np.exp(-t*48)),.0005)
def buzz(d=.12):
    t=T(d); return fade(nrm(np.sign(np.sin(2*np.pi*120*t))*.4+filt(nz(d)[:len(t)],3000)*(rng.random(len(t))>.6)*.7),.002,.02)
def heart():
    d=.5; t=T(d); one=lambda s,a: a*np.where(t>s,np.sin(2*np.pi*(50+22*np.exp(-(t-s)*35))*(t-s))*np.exp(-np.maximum(t-s,0)*20),0); return fade(nrm(np.tanh(2.2*(one(0,1)+one(.17,.75)))))
def riser(d=1.,f0=180,f1=3600):
    t=T(d); u=t/d; return fade(nrm(svf(nz(d)[:len(t)],f0*(f1/f0)**u,2.2)*u**2+.35*np.sin(2*np.pi*np.cumsum(110*(5**u))/SR)*u**2.5),.01,.008)
def drone(d,f=36.7):
    t=T(d); x=sum(a*np.sin(2*np.pi*f*k*t+p+.5*np.sin(2*np.pi*.13*k*t)) for k,a,p in((1,1,0),(2,.55,1),(2.02,.4,2),(3,.22,.5),(4.03,.12,2.2)))+.6*filt(nz(d)[:len(t)],60,240)*(.6+.4*np.sin(2*np.pi*.31*t)); return fade(nrm(x),.4,.02)
def crickets(d):
    t=T(d); g=(np.sin(2*np.pi*15*t)>0)*(np.sin(2*np.pi*.9*t+1)>-.2); g=np.convolve(g.astype(float),np.ones(300)/300,'same'); return fade((np.sin(2*np.pi*4400*t)+.5*np.sin(2*np.pi*4730*t+1))*g*.5,.3,.05)
def birds(d):
    x=np.zeros(int(d*SR)); 
    for k in range(int(d*2.2)):
        s=rng.uniform(0,d-.3); f=rng.uniform(2600,4200); 
        for j in range(rng.integers(2,5)):
            i=int((s+j*.085)*SR); u=T(.06); m=min(len(u),len(x)-i)
            if m>0: x[i:i+m]+=(np.sin(2*np.pi*(f+rng.uniform(-900,1500)*u/.06)*u)*np.hanning(len(u)))[:m]*rng.uniform(.3,1)
    return nrm(x)
def ir(d=1.2,bright=5000,pre=.012):
    t=T(d); L=filt(nz(d)[:len(t)],180,bright)*np.exp(-t*6.9/d); R=filt(nz(d)[:len(t)],180,bright)*np.exp(-t*6.9/d); z=np.zeros(int(pre*SR)); h=np.stack([np.r_[z,L],np.r_[z,R]],1); return h/np.sqrt((h**2).sum(0))
def rev(x,h): return np.stack([fftconvolve(x if x.ndim==1 else x[:,c],h[:,c]) for c in(0,1)],1)
