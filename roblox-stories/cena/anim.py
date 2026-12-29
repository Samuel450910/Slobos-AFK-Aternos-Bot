import math, random
D0=dict(oR=6,oL=6,eR=8,eL=8,sq=1.0,hs=1.0)
def clamp(x,a=0.,b=1.): return max(a,min(b,x))
def ease(x,k='io'):
    x=clamp(x)
    if k=='io': return x*x*(3-2*x)
    if k=='o': return 1-(1-x)**3
    if k=='i': return x**3
    if k=='l': return x
    if k=='b': c=1.9; return 1+(c+1)*(x-1)**3+c*(x-1)**2          # overshoot
    if k=='e': return 1 if x>=1 else 1-2**(-9*x)*math.cos(x*13)    # elastico
    if k=='h': return 1.0 if x>=1 else 0.0
def lerp(a,b,w):
    return tuple(p+(q-p)*w for p,q in zip(a,b)) if isinstance(a,(tuple,list)) else a+(b-a)*w
def kf(t,K):
    if t<=K[0][0]: return K[0][1]
    for i in range(1,len(K)):
        if t<=K[i][0]:
            t0,v0=K[i-1][:2]; t1,v1=K[i][:2]; return lerp(v0,v1,ease((t-t0)/max(1e-6,t1-t0),K[i][2] if len(K[i])>2 else 'io'))
    return K[-1][1]
def mix(a,b,w):
    r={}
    for k in set(a)|set(b):
        z=(0,0,0) if k=='loc' else D0.get(k,0.0); r[k]=lerp(a.get(k,z),b.get(k,z),w)
    return r
def seq(t,K):
    if t<=K[0][0]: return dict(K[0][1])
    for i in range(1,len(K)):
        if t<=K[i][0]: return mix(K[i-1][1],K[i][1],ease((t-K[i-1][0])/max(1e-6,K[i][0]-K[i-1][0]),K[i][2] if len(K[i])>2 else 'io'))
    return dict(K[-1][1])
def add(a,**k):
    r=dict(a)
    for n,v in k.items(): r[n]=(r.get(n,D0.get(n,0.0))+v)
    return r
def put(a,**k): r=dict(a); r.update(k); return r
def n1(t,s=0): return (math.sin(t*1.7+s*3.1)+.6*math.sin(t*2.9+s*1.7)+.35*math.sin(t*5.3+s*.7))/1.95
def idle(p,t,s=0,k=1):
    return add(p,ut_p=1.4*k*math.sin(t*2.4+s),hr=1.6*k*n1(t,s),hy=2.2*k*n1(t*.8,s+2),oR=2*k*(1+math.sin(t*2.4+s+.5)),oL=2*k*(1+math.sin(t*2.4+s+.9)),eR=2*k*math.sin(t*2.1+s),eL=2*k*math.sin(t*2.2+s+1))
def walk(ph,a=1.0,arms=1.0):
    s=math.sin(2*math.pi*ph); c=math.cos(2*math.pi*ph)
    kR=max(0,-c)*0+48*a*max(0,math.sin(2*math.pi*ph-1.9+math.pi))**1.4+6; kL=48*a*max(0,math.sin(2*math.pi*ph-1.9))**1.4+6
    return dict(lfR=30*a*s+3,lfL=-30*a*s+3,kR=kR,kL=kL,aR=-(30*a*s)*.45+kR*.35,aL=(30*a*s)*.45+kL*.35,fR=-34*a*arms*s,fL=34*a*arms*s,eR=22+16*max(0,-s)*arms,eL=22+16*max(0,s)*arms,bz=-.10*a+.10*a*abs(math.cos(2*math.pi*ph+.4)),ut_y=9*a*s,lt_y=-5*a*s,hy=-3*a*s,ut_p=4*a,hr=1.5*s,oR=7,oL=7,lt_r=2.5*a*c)
SIT=dict(bz=-1.05,lfR=86,lfL=86,kR=84,kL=84,loR=3,loL=3,fR=36,fL=36,eR=50,eL=50,oR=4,oL=4,ut_p=4)
def flail(t,s=0,k=1): return dict(fR=90+70*math.sin(t*17+s),fL=90+70*math.sin(t*15+s+2),oR=60+40*math.sin(t*13+s),oL=60+40*math.sin(t*14+s+1),eR=30,eL=30,lfR=40*math.sin(t*16+s),lfL=-40*math.sin(t*15+s),kR=40+30*math.sin(t*12),kL=40+30*math.cos(t*13),loR=20,loL=20)
def shake(t,a,f=23): return (a*math.sin(t*f*1.0)*.7+a*math.sin(t*f*1.7+1)*.4,a*math.cos(t*f*1.3)*.6+a*math.sin(t*f*2.1+2)*.4)
def blink(t,s=0):
    x=(t+s*1.37)%(2.6+.5*(s%3)); return 0.0 if x<.09 else (.5 if x<.13 else 1.0)
