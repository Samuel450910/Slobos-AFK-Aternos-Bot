from sets import *
from anim import *
from timeline import *
import faces, hashlib, json as js
FD=ROOT+'facecache/'; os.makedirs(FD,exist_ok=True)
SHOT={}
def shot(n):
    def d(f): SHOT[n]=f; return f
    return d
ST={k:s/FPS for k,s,e in shots()}; DUR={k:(e-s)/FPS for k,s,e in shots()}
def rel(sh,line): return LN[line]-ST[sh]
def talk(line,T,amp=.75):
    i=(T-LN[line])*FPS; E=ENV[line]; 
    if i<0 or i>=len(E['e'])-1: return dict(mo=0.0)
    a=int(i); f=i-a; e=E['e'][a]*(1-f)+E['e'][a+1]*f; b=E['b'][a]*(1-f)+E['b'][a+1]*f
    return dict(mo=(e**.8)*amp if e>.10 else 0.0,mr=clamp((.16-b)*4,0,.75),mw=.85+.5*clamp(b-.15,0,.5))
def setface(ch,kind,**p):
    p={k:(round(float(v)*24)/24 if v is not None else None) for k,v in p.items()}
    h=hashlib.md5((kind+js.dumps(p,sort_keys=True)).encode()).hexdigest()[:16]; f=FD+f'{kind}_{h}.png'
    if not os.path.exists(f): faces.draw(kind,p,f,640)
    ch.face(f)
def SF(ch,**p): setface(ch,ch.name if ch.name in('dec','ami','prof') else ch.name,**p)
def pointer(ch,side='L'):
    m=mat('ptr','b98348',.5); e=empty('ptr',ch.j['ha'+side],(0,-.05,-.36)); cyl('ptr1',.05,2.6,m,e,(0,-.0,-1.0),n=10,r2=.075); ball('ptr2',.09,.09,.09,mat('ptrt','e03a2a',.3),e,(0,0,-2.32),n=10,k=6); e.rotation_euler=(R(-8),0,0); return e
def hcam(c,t,loc,tgt,lens,amp=.03,**k):
    a,b=n1(t*1.1,1)*amp,n1(t*.9,5)*amp; aim(c,(loc[0]+a,loc[1],loc[2]+b),(tgt[0]+a*.4,tgt[1],tgt[2]+b*.3),lens,**k)
def puff(n,loc,col='ffffff',seed=0,r=.5):
    rr=random.Random(seed); m=mat('puff'+col,col,1,emit=.25); L=[]
    for i in range(n): o=ball('pf',1,1,1,m,None,loc,n=12,k=7); L.append((o,rr.uniform(0,6.28),rr.uniform(.4,1),rr.uniform(-.3,1),rr.uniform(.6,1.2)*r))
    def u(t,spread=2.5,life=.8):
        for o,a,v,z,s in L:
            q=clamp(t/life); k=s*(ease(min(1,q*5),'o'))*(1-ease(q,'i')) if 0<t<life else 0.0; d=spread*v*ease(q,'o'); o.location=(loc[0]+math.cos(a)*d,loc[1]+math.sin(a)*d*.5,loc[2]+z*d+.6*q); o.scale=(max(k,1e-4),)*3
    return u
# ================================================================ CENA 1
@shot('s1a')
def _(c):
    X=exterior(); d=make_dec(); a=make_ami(); al=make_al(0); pf=puff(12,(0,18,3.5),r=1.3); D=DUR['s1a']; t0=.22
    def u(t,T):
        for e,s in((X['doorL'],-1),(X['doorR'],1)): e.rotation_euler=(0,0,R(s*112*kf(t,[(t0-.05,0),(t0+.12,1.0,'o'),(t0+.5,.9),(t0+1.2,.93)])))
        pf(t-t0+.03,4.5,.9)
        cl=kf(t,[(0,(-15,-19,24)),(.9,(-8,-22,17)),(1.9,(-1.5,-25.5,7.0)),(D,(.3,-21.5,4.4),'o')]); tg=kf(t,[(0,(0,20,9)),(.9,(0,16,8)),(1.9,(0,8,6.5)),(D,(0,8,6.3))]); aim(c,cl,tg,kf(t,[(0,30),(D,34)]),roll=kf(t,[(0,-9),(1.3,4),(D,0)]))
        q=(t-t0)/1.25; L0=(0,18.5,3.2); L1=(-3.4,-26,17); 
        if 0<=q<1.25: w=q; al.pose(put(flail(t,0),loc=(L0[0]+(L1[0]-L0[0])*w,L0[1]+(L1[1]-L0[1])*w,L0[2]+(L1[2]-L0[2])*w+7*math.sin(math.pi*min(1,w))*.8),pitch=-70+t*430,spin=t*160,yaw=0)); al.face(TEX+'al0_o.png')
        else: al.pose(dict(loc=(0,60,-20)))
        # os dois caminham e acompanham o voo com a cabeca
        v=4.6; y=-17.5+v*min(t,D*.8)-0*t; look=kf(t,[(.45,0),(.75,1,'o')]); tr=kf(t,[(.8,0),(1.45,1)]); ph=v*min(t,1.0)/5.2; st=kf(t,[(.6,1),(1.0,0)]); y=-15.5+v*(min(t,1.0)-.5*max(0,min(t,1.0)-.6)**2/.4)
        for ch,x,s,yw in((d,-1.75,0,1),(a,1.75,.35,-1)):
            p=mix(idle({},t,s),walk(ph+s,1.0),st); p=put(p,loc=(x,y,0),yaw=180); 
            h=kf(t-.08*s,[(.35,0),(.7,-34,'o'),(1.5,-42),(1.9,-20),(2.6,-4)]); p=add(p,hp=h,hy=yw*0,fR=kf(t,[(.5,0),(.8,26,'b'),(2.2,6)]),fL=kf(t,[(.5,0),(.8,22,'b'),(2.2,6)]),eR=30*look*(1-tr),eL=30*look*(1-tr),bz=-.0)
            ch.pose(p)
        SF(d); SF(a,curve=1)
    return u
@shot('s1b')
def _(c):
    exterior(); area('fc',(-3,-20,8),(0,-10,4),4,900,'fff0dc'); d=make_dec(); a=make_ami(); warn_sign(-4.0,-7.6,10); D=DUR['s1b']; A=rel('s1b','a1')
    def u(t,T):
        hcam(c,t,kf(t,[(0,(.9,-23.0,3.4)),(D,(.1,-20.6,3.7),'l')]),(.25,-10,kf(t,[(0,4.7),(D,4.35)])),35,f=2.2,focus=(0,-10.2,4))
        # Decorar: assustado olhando para o ceu -> encara o amigo
        p=seq(t,[(0,dict(hp=-24,hy=6,fR=20,fL=26,eR=62,eL=58,oR=16,oL=16,ut_p=-7)),(.7,dict(hp=-14,hy=4,fR=14,fL=20,eR=48,eL=46,oR=13,oL=13,ut_p=-4)),(1.25,dict(hp=2,hy=32,ut_y=14,fR=6,fL=30,eR=20,eL=70,oL=10,oR=10)),(A,dict(hp=2,hy=30,ut_y=12,fL=20,eL=50,oL=9)),(A+.7,dict(hp=6,hy=38,hr=8,ut_y=16,fR=10,eR=30,fL=8,eL=22),'b'),(D,dict(hp=8,hy=34,hr=10,ut_y=14,fR=12,eR=34,fL=8,eL=22))])
        d.pose(put(idle(p,t,0),loc=(-1.75,-10.2,0),yaw=8))
        w=kf(t,[(.8,0),(1.2,1)]); SF(d,open=kf(t,[(0,1.7),(.8,1.7),(1.2,1.25),(A+.6,1.05),(A+.9,.75)])*blink(t+.4,1),ps=kf(t,[(0,.55),(.9,.6),(1.3,1)]),brow=kf(t,[(0,.9),(1.0,.8),(1.5,.4),(A+.8,.1)]),browR=kf(t,[(A+.5,.4),(A+.8,1.1,'b')]) if t>A+.4 else None,smirk=0,mo=kf(t,[(0,.75),(.6,.7),(1.05,.0)]),mr=.8,mw=.7,px=kf(t,[(.8,0),(1.1,.75)]),py=kf(t,[(0,-.8),(.9,-.5),(1.2,0)]),curve=-.25*w,sweat=kf(t,[(A+.5,0),(A+.8,1)]))
        # Amigo: olha o voo, ri e da de ombros
        q=seq(t,[(0,dict(hp=-24,hy=-4,fR=96,eR=95,oR=16,tR=20,ut_p=-6)),(.9,dict(hp=-20,hy=-6,fR=96,eR=95,oR=16,tR=20,ut_p=-5)),(1.5,dict(hp=0,hy=-26,fR=16,eR=30,fL=8,ut_y=-8)),(A-.05,dict(hp=4,hy=-22,fR=14,eR=30,fL=14,eL=30,ut_p=3)),(A+.32,dict(hp=-8,hy=-6,hr=-9,fR=34,fL=34,eR=92,eL=92,oR=42,oL=42,tR=-28,tL=-28,ut_p=-6,bz=.07,wR=-20,wL=-20),'b'),(A+1.15,dict(hp=-4,hy=-20,hr=8,fR=30,fL=30,eR=88,eL=88,oR=36,oL=36,tR=-24,tL=-24,ut_p=-3),'b'),(A+1.7,dict(hp=-3,hy=-24,hr=-6,fR=26,fL=64,eR=60,eL=40,oR=28,oL=26,ut_y=-12),'b'),(D,dict(hp=0,hy=-22,hr=-4,fR=16,fL=60,eR=50,eL=44,oR=18,oL=24,ut_y=-12))])
        a.pose(put(idle(q,t,3),loc=(1.75,-10.6,0),yaw=-8)); tk=talk('a1',T,.8); lau=t>A+.1
        SF(a,open=(kf(t,[(0,1.45),(1.0,1.4),(1.5,1)])*blink(t,2)) if not lau else kf(t,[(A+.1,.8),(A+.3,1.0)])*blink(t,1),ps=kf(t,[(0,.6),(1.2,1)]),brow=kf(t,[(0,.9),(1.2,.3),(A,.6)]),curve=kf(t,[(1.0,0),(1.4,.9)]),px=kf(t,[(1,0),(1.4,-.6),(A+.2,-.2),(A+1.2,-.6)]),py=kf(t,[(0,-.7),(1.0,-.6),(1.3,0)]),**(tk if t>A else dict(mo=kf(t,[(0,.5),(1.0,.5),(1.3,0)]),mr=.8 if t<1.2 else 0)))
    return u
@shot('s1c')
def _(c):
    e,h=bell_set(); 
    def u(t,T):
        s=math.sin(t*2*math.pi*13); e.rotation_euler=(0,R(5*s),R(2*s)); e.location=(.05*s,.7,3+.03*math.cos(t*90)); h.rotation_euler=(0,R(16*s),0); sx,sy=shake(t,.05); aim(c,(1.6+sx-.8*t,-5.6+1.3*t,2.3+sy),(0,.6,2.85),34,roll=-7+5*t)
    return u
# ================================================================ CENA 2 - sala 1
COL=[-4.95,-1.5,1.5,4.95]; ROW=[3.0,-1.4,-5.8]
def room1(rows=3):
    classroom(1); d=make_dec(); a=make_ami(); p=make_prof(); S=[]; k=0
    for j,y in enumerate(ROW[:rows]):
        for i,x in enumerate(COL):
            desk(x,y,180,book=['d23a3a','2f7fd0','2fa866','8e4fd0'][(i+j)%4],seed=i+j*4); chair(x,y-1.9,180,['3a7bd5','e8862a','35a86a'][j])
            if j==0 and i==2: s=d
            elif j==0 and i==1: s=a
            else: s=make_al(k); k+=1
            s.pose(put(SIT,loc=(x,y-1.95,0),yaw=180)); s.seat=(x,y-1.95,0)
            if s not in(d,a): S.append(s)
    return d,a,p,S
@shot('s2a')
def _(c):
    d,a,p,S=room1(); pointer(p,'L'); D=DUR['s2a']
    def u(t,T):
        hcam(c,t,kf(t,[(0,(3.2,-10.6,8.6)),(D,(1.0,-7.4,6.4),'o')]),kf(t,[(0,(0,9,6.4)),(D,(-.4,9,6.4))]),30,f=5.6,focus=(0,7,5))
        q=seq(t,[(0,dict(loc=(-4.6,6.6,0),yaw=20,fL=20,eL=40)),(.55,dict(loc=(-3.2,6.6,0),yaw=8,fL=20,eL=40)),(.95,dict(loc=(-2.9,6.6,0),yaw=4,fL=158,eL=4,oL=22,hy=-14,ut_r=4,ut_p=-4),'b'),(1.6,dict(loc=(-2.9,6.6,0),yaw=4,fL=150,eL=6,oL=20,hy=4,ut_p=0)),(1.85,dict(loc=(-2.9,6.6,0),yaw=4,fL=160,eL=2,oL=22,hy=4,ut_p=-3),'b'),(D,dict(loc=(-2.9,6.6,0),yaw=4,fL=156,eL=3,oL=22,hy=6))])
        if t<.6: q=add(q,**{k:v*(1-ease(max(0,t-.3)/.3)) for k,v in walk(t*1.1,.8,.3).items() if k[0] in 'lka' and k not in('lt_y','lt_r')})
        p.pose(q); SF(p,open=.95*blink(t+1,1),ang=.35)
        for s,sd in((d,0),(a,1)): s.pose(idle(put(SIT,loc=s.seat,yaw=180,hp=-6),t,sd))
        for i,s in enumerate(S): s.pose(idle(put(SIT,loc=s.seat,yaw=180,hp=-5),t,i,.6))
    return u
@shot('s2b')
def _(c):
    classroom(1); p=make_prof(); pointer(p,'L'); D=DUR['s2b']
    def u(t,T):
        im=clamp(1-t/.35); sx,sy=shake(t,.05*im); aim(c,kf(t,[(0,(.6,-5.4,5.0)),(.16,(-.3,-3.0,5.2),'o'),(D,(-.4,-2.4,5.3),'l')]),kf(t,[(0,(-.4,7,6.6)),(.16,(-.5+sx,7,6.9+sy),'o'),(D,(-.5,7,6.95))]),36,f=4,focus=(-1.2,6.2,6),roll=kf(t,[(0,4),(.2,-2,'b'),(D,-1)]))
        q=seq(t,[(0,dict(fL=150,eL=8,oL=24,fR=40,eR=90,ut_p=-6)),(.14,dict(fL=164,eL=0,oL=26,fR=74,eR=66,oR=-6,tR=0,ut_p=8,hp=5),'b'),(D,dict(fL=160,eL=2,oL=26,fR=72,eR=70,oR=-6,ut_p=7,hp=6))]); p.pose(put(idle(q,t,1,.5),loc=(-1.25,6.6,0),yaw=-3)); SF(p,open=1.12,ps=.8,ang=1,brow=-.3,**talk('p1',T,.95))
    return u
def sneeze_face(T):
    x=T-LN['a2']; b=kf(x,[(0,.0),(.35,.45),(.75,.12),(.95,.2),(1.45,.75),(1.7,.6),(2.02,1.0)]); return x,b
@shot('s2c')
def _(c):
    d,a,p,S=room1(); D=DUR['s2c']
    for s in S: s.face(s and TEX+f'{s.name[:2]}{int(s.name[2:])%8}_s.png')
    p.pose(dict(loc=(0,60,-30)))
    def u(t,T):
        x,b=sneeze_face(T); hcam(c,t,kf(t,[(0,(.25,9.5,4.9)),(D,(-.2,8.3,4.6),'l')]),(-.2,1.2,3.75),kf(t,[(0,27.5),(D,29)]),f=2.4,focus=(0,1.0,4))
        # amigo
        q=put(SIT,loc=a.seat,yaw=180,hp=-4-30*b,ut_p=2-13*b,fR=36+30*b,eR=50+48*b,oR=4+8*b,fL=36+18*b,eL=50+42*b,oL=4+10*b,hr=3*math.sin(t*30)*b,bz=-1.05+.05*b); a.pose(q)
        SF(a,open=kf(b,[(0,.95),(.4,.55),(1,.22)]),brow=.4+.6*b,ang=-.7*b,mo=.12+.55*b,mr=.75,mw=.8,red=clamp(b*1.5),py=-.4*b,blush=b*.6)
        # Decorar percebe
        q=seq(x,[(.2,dict(hy=0,hp=0)),(.5,dict(hy=36,hp=2,ut_y=8),'b'),(.95,dict(hy=32,hp=4,ut_y=9)),(1.15,dict(hy=26,ut_y=16,fR=52,eR=104,oR=-4,wR=-20,fL=52,eL=104,oL=-6,wL=-20,bz=.10),'b'),(1.45,dict(hy=18,ut_y=16,fR=58,eR=98,oR=0,wR=-20,fL=56,eL=100,oL=-4,wL=-20,bz=.05)),(1.75,dict(hy=28,ut_y=18,fR=60,eR=96,oR=-2,wR=-20,fL=58,eL=98,oL=-6,wL=-20,bz=.12))])
        k=clamp((x-1.1)/.2); q=add(q,oR=5*k*math.sin(t*24),oL=5*k*math.sin(t*24+1),hy=7*k*math.sin(t*20)); base=dict(SIT); base['bz']=-1.05; r=add(base,**{k2:v for k2,v in q.items() if k2 not in('fR','fL','eR','eL','oR','oL')})
        w=ease((x-.95)/.25); 
        for kk in('fR','fL','eR','eL','oR','oL'): r[kk]=lerp(SIT[kk],q.get(kk,SIT[kk]),w)
        d.pose(put(r,loc=d.seat,yaw=180)); o=kf(x,[(.3,1),(.5,1.45,'b'),(1.0,1.5),(1.2,1.8,'b')]); SF(d,open=o if x>.35 else blink(t+1,2),ps=kf(x,[(.3,1),(.6,.7),(1.2,.5)]),px=kf(x,[(.2,0),(.4,.8)]),brow=kf(x,[(.3,0),(.6,.8)]),smirk=0 if x>.3 else 1,grit=kf(x,[(1.0,0),(1.2,.9)]),curve=-.4,sweat=kf(x,[(.9,0),(1.2,1)]),sy=(t*.8)%1)
        for i,s in enumerate(S): s.pose(idle(put(SIT,loc=s.seat,yaw=180),t,i,.6))
    return u
@shot('s2d')
def _(c):
    d,a,p,S=room1(); D=DUR['s2d']; p.pose(dict(loc=(0,60,-30))); hit=LN['a2']+2.12-ST['s2d']; rr=random.Random(5); pp=mat('paper','fbfbf6',.8); P=[]
    for i in range(12): P.append((rbox('pp',.5,.68,.012,pp,None,(a.seat[0],2.4,2.1),b=.003,c=.003,seg=1,n=2),rr.choice([-1,1])*rr.uniform(1.5,4.2),rr.uniform(1.0,4.5),rr.uniform(2.0,7.2),rr.uniform(0,360),rr.uniform(-700,700)))
    dm=mat('drop','a8e4ff',.1,spec=.8); G=[(ball('g',.045,.045,.045,dm,None,(0,-50,0),n=8,k=5),rr.uniform(-3.2,3.2),rr.uniform(4,9),rr.uniform(-1.6,2.6)) for i in range(22)]
    def u(t,T):
        q=t-hit; b=1 if q>0 else 0; im=clamp(1-q/.55)*b; sx,sy=shake(t,.22*im)
        aim(c,kf(t,[(0,(-1.1,6.9,4.5)),(hit,(-1.35,5.9,4.4)),(hit+.10,(-1.2,7.6,4.7),'o'),(D,(-1.0,7.9,4.8))]),(a.seat[0]+sx,1.0,kf(t,[(0,4.15),(hit,4.25),(hit+.1,3.85,'o')])+sy),40,roll=kf(t,[(0,0),(hit,-5),(hit+.08,6,'o'),(hit+.5,1)]),f=2.2,focus=(a.seat[0],1.3,4))
        pull=kf(t,[(0,.7),(hit-.05,1.0)]); snap=kf(q,[(0,0),(.09,1,'o'),(.55,.9),(D-hit,.55)])
        a.pose(put(SIT,loc=a.seat,yaw=180,hp=lerp(-34*pull,-4,snap),ut_p=lerp(-14*pull,24,snap),fR=lerp(66,30,snap),fL=lerp(56,24,snap),eR=lerp(98,40,snap),eL=lerp(92,40,snap),oR=lerp(12,34,snap),oL=lerp(12,34,snap),hr=(3*math.sin(t*34) if not b else 0),bz=-1.05+lerp(.06*pull,-.02,snap)+.35*math.sin(math.pi*clamp(q/.3))*b,hs=1+.10*math.sin(math.pi*clamp(q/.22))*b))
        if not b: SF(a,open=.2,brow=1,ang=-.8,mo=.75+.15*pull,mr=.8,mw=.85,red=1,blush=.7)
        else: SF(a,open=kf(q,[(0,0),(.55,0),(.7,1.5,'b')]),ps=.6,brow=kf(q,[(0,-.6),(.5,-.5),(.7,1)]),ang=kf(q,[(0,1),(.5,1),(.7,-.4)]),mo=kf(q,[(0,1.05),(.35,.8),(.6,.12)]),mw=kf(q,[(0,1.25),(.5,.8)]),mr=kf(q,[(0,0),(.5,.4)]),red=1,curve=-.3)
        for o,vx,vy,vz,r0,w in P:
            if q<=0: o.location=(a.seat[0]+vx*.12,2.6+vy*.05,2.04+r0*.0002)
            else: o.location=(a.seat[0]+vx*q*1.2+.25*math.sin(q*7+r0),2.6+vy*q*.42,max(.05,2.1+vz*q-4.2*q*q)); o.rotation_euler=(R(r0+w*q),R(w*.7*q),R(r0))
        for o,vx,vy,vz in G: o.location=(a.seat[0]+vx*q,2.2+vy*q,3.7+vz*q-5*q*q) if q>0 else (0,-50,0)
        d.pose(put(SIT,loc=d.seat,yaw=180,hy=lerp(30,14,snap),ut_r=lerp(0,-14,snap),ut_y=12,fR=lerp(80,120,snap),eR=lerp(30,95,snap),oR=20,fL=lerp(76,110,snap),eL=lerp(40,100,snap),hr=lerp(0,-14,snap))); SF(d,open=0 if b and q<.5 else 1.8,ps=.5,px=.7,smirk=0,grit=.9,brow=.7,sweat=1)
        for i,s in enumerate(S): s.pose(put(SIT,loc=s.seat,yaw=180,ut_p=lerp(4,-10,snap),hp=lerp(0,-10,snap)))
    return u
@shot('s2e')
def _(c):
    d,a,p,S=room1(); D=DUR['s2e']; p.pose(dict(loc=(0,60,-30)))
    for s in S: s.face(TEX+f'al{int(s.name[2:])%8}_s.png')
    fx,fy,_z=a.seat
    def u(t,T):
        hcam(c,t,kf(t,[(0,(.5,9.4,6.6)),(D,(-.8,7.7,5.2),'l')]),kf(t,[(0,(0,-1.5,3.2)),(D,(-.9,-.6,3.4))]),kf(t,[(0,29),(D,33)]),f=4,focus=(fx,fy,4))
        for i,s in enumerate(S+[d]):
            dx,dy=fx-s.seat[0],fy-s.seat[1]; an=math.degrees(math.atan2(dx,-dy))    # yaw mundial para olhar o amigo
            q=((an-180+180)%360)-180; q=max(-88,min(88,q)); st=.18+.05*(i%4); w=kf(t,[(st,0),(st+.95,1,'io')]); w=round(w*7)/7*.35+w*.65
            s.pose(put(SIT,loc=s.seat,yaw=180,hy=q*w*.92,ut_y=q*w*.22,hp=2))
        SF(d,open=1.5,ps=.6,px=.9,brow=.7,smirk=0,curve=-.6,sweat=1,sy=t*.4)
        a.pose(put(SIT,loc=a.seat,yaw=180,ut_p=kf(t,[(0,22),(.5,2,'b')]),hp=kf(t,[(0,24),(.5,0,'b')]),hy=kf(t,[(.6,0),(.95,-34),(1.3,30),(D,20)]),ut_r=1.5*math.sin(t*26),bz=-1.05-.10*ease((t-.8)/.6),fR=30,fL=30,oR=2,oL=2,eR=80,eL=80)); SF(a,open=1.4,ps=.5,px=kf(t,[(.6,0),(.95,-.7),(1.3,.7),(D,.4)]),brow=1,ang=-.6,curve=.7,mo=0,sweat=1,red=.8,sy=t*.5)
    return u
@shot('s2f')
def _(c):
    classroom(1); p=make_prof(); D=DUR['s2f']; area('gl',(1.5,-1,6.5),(-1,7,6),1.2,60,'ffffff')
    def u(t,T):
        aim(c,kf(t,[(0,(-.6,-1.0,5.4)),(.55,(-.75,1.7,6.1),'io'),(D,(-.78,2.3,6.25),'l')]),(-1.0,7,6.45),kf(t,[(0,46),(D,48)]),f=1.8,focus=(-1,5.9,6.4),roll=kf(t,[(0,0),(D,-3)]))
        p.pose(dict(loc=(-1,6.6,0),yaw=0,fR=22,eR=70,fL=22,eL=70,oR=-4,oL=-4,ut_p=5,hp=kf(t,[(0,14),(.5,4)]),hr=kf(t,[(0,0),(D,4)]))); SF(p,open=kf(t,[(0,.6),(.35,.62),(.55,1.08,'b')]),ps=.75,ang=1,brow=-.35,shade=kf(t,[(0,.1),(D,.45)]),curve=-.5)
    return u
@shot('s2g')
def _(c):
    d,a,p,S=room1(2); D=DUR['s2g']; p.pose(dict(loc=(0,60,-30))); a.pose(dict(loc=(0,60,-30)))
    def u(t,T):
        im=clamp(1-t/.3)+clamp(1-abs(t-.62)/.12); sx,sy=shake(t,.07*im); aim(c,kf(t,[(0,(2.0,7.4,4.6)),(.14,(1.85,5.4,4.35),'o'),(.55,(1.85,5.2,4.35)),(.68,(1.8,4.35,4.3),'o'),(D,(1.8,4.2,4.3))]),(1.75+sx,1.0,4.2+sy),40,f=2,focus=(1.75,1.5,4.2),roll=kf(t,[(0,-6),(.14,3,'b'),(.55,2),(.68,-5,'b')]))
        w=kf(t,[(0,0),(.16,1,'b')]); q=put(SIT,loc=d.seat,yaw=180,fR=lerp(60,118,w),fL=lerp(60,118,w),eR=lerp(60,122,w),eL=lerp(60,122,w),oR=lerp(6,30,w),oL=lerp(6,30,w),tR=-34*w,tL=-34*w,hp=kf(t,[(0,8),(.16,-9,'b'),(.55,-6),(.7,-12,'b')]),ut_p=lerp(8,-5,w),bz=-1.05+.14*math.sin(math.pi*clamp(t/.25)),hs=1+.08*clamp(1-abs(t-.68)/.14),hr=3*math.sin(t*38)*clamp(1-t),ut_r=2*math.sin(t*33)); d.pose(q)
        SF(d,open=kf(t,[(0,1.2),(.14,1.9,'b'),(.55,1.8),(.68,2.25,'b')]),ps=kf(t,[(0,.8),(.14,.5),(.68,.28)]),brow=kf(t,[(0,.2),(.16,1.2,'b'),(.7,1.6)]),smirk=0,mo=kf(t,[(0,.3),(.16,1.0,'b'),(.68,1.3,'b')]),mw=.8,mr=.25,sweat=1,sy=(t*1.2)%1)
        for i,s in enumerate(S): s.pose(put(SIT,loc=s.seat,yaw=180,hy=20))
    return u
# ================================================================ CENA 3 - sala 2
CC=['e74c5e','f2b21c','35a86a','3a7bd5','8e4fd0','e8862a']
def room2(ns=8):
    classroom(2); k=0; S=[]; d=make_dec(); a=make_ami(); p=make_prof(); n=0
    for j,y in enumerate((2.2,-2.2,-6.6)):
        for i,x in enumerate(COL):
            chair(x,y-1.45,180,CC[(i*2+j)%6]); n+=1
            if j==0 and i==2: s=d
            elif j==0 and i==1: s=a
            elif k<ns: s=make_al(k); k+=1; S.append(s); s.face(TEX+f'al{int(s.name[2:])%8}_s.png')
            else: continue
            s.seat=(x,y,0); s.pose(dict(loc=s.seat,yaw=180))
    return d,a,p,S
ATT=dict(oR=2,oL=2,eR=4,eL=4,hp=-3)
@shot('s3a')
def _(c):
    d,a,p,S=room2(9); D=DUR['s3a']
    def u(t,T):
        hcam(c,t,kf(t,[(0,(-4.2,-11.6,9.3)),(D,(2.6,-10.6,8.9),'io')]),kf(t,[(0,(.6,9,4.9)),(D,(-.1,9,5.2))]),30,f=5.6,focus=(0,4,5),roll=kf(t,[(0,-3),(D,1)]))
        x=kf(t,[(0,-5.6),(D,2.6,'l')]); p.pose(put(walk(t*1.15,.85,.0),loc=(x,6.3,0),yaw=90,fR=-34,fL=-34,eR=52,eL=52,oR=-6,oL=-6,hy=-55 if t<D*.62 else -55+30*ease((t-D*.62)/.4))); SF(p,open=.95*blink(t,1),ang=.5,px=-.4)
        for i,s in enumerate(S+[d,a]): s.pose(idle(put(ATT,loc=s.seat,yaw=180,hy=clamp((x-s.seat[0])*-4,-30,30)),t,i,.5))
        SF(d); SF(a)
    return u
@shot('s3b')
def _(c):
    d,a,p,S=room2(8); D=DUR['s3b']
    def u(t,T):
        hcam(c,t,kf(t,[(0,(.4,9.6,4.6)),(D,(-.7,8.0,3.9),'l')]),kf(t,[(0,(-.25,1.8,3.5)),(D,(-.6,1.6,3.2))]),28,f=2.6,focus=(-.8,2.0,3.5))
        x=kf(t,[(0,6.8),(D,-7.4,'l')]); p.pose(put(walk(t*1.2,.85,0),loc=(x,-.3-1.9,0),yaw=-90,fR=-34,fL=-34,eR=52,eL=52,oR=-6,oL=-6,hy=0)); SF(p,open=.95,ang=.5)
        tr=math.sin(t*40); w=kf(t,[(0,.0),(.6,.35),(1.0,.3),(1.55,.55),(D,.93,'io')]); lk=kf(t,[(.5,0),(.75,1),(1.15,1),(1.35,-.5),(1.6,-.5),(1.8,0)])
        a.pose(dict(loc=(a.seat[0],a.seat[1]-.55*w,0),yaw=180,bz=-.95*w,lfR=74*w,lfL=74*w,kR=80*w+2*tr,kL=80*w-2*tr,aR=-6*w,aL=-6*w,ut_p=16+22*w,loR=5,loL=5,hp=kf(t,[(0,18),(.5,14),(.75,-4),(1.3,4),(D,-14)])-6*w,hy=62*lk,ut_y=14*lk,fR=10+30*w,fL=10+30*w,oR=14+10*w,oL=14+10*w,eR=16+30*w,eL=16+30*w,hr=4*math.sin(t*3),lt_r=2.0*math.sin(t*3)+.4*tr))
        SF(a,open=kf(t,[(0,.45),(.6,.5),(.75,.9),(1.7,.8),(D,.35)])*(1 if t<1.8 else 1),brow=.5,ang=-.8,mo=.28+.16*math.sin(t*11),mr=.6,mw=.75,sweat=1,sy=(t*.7)%1,blush=.8,px=.6*lk,curve=kf(t,[(1.6,-.3),(2.2,.8)]))
        q=seq(t,[(0,put(ATT)),(1.75,put(ATT,hy=0)),(2.05,dict(hy=40,hp=6,ut_y=12,oR=10,oL=10,fR=10,fL=10,eR=24,eL=24),'b'),(D,dict(hy=42,hp=10,ut_y=16,oR=14,oL=12,fR=24,fL=16,eR=44,eL=40))]); d.pose(put(q,loc=d.seat,yaw=180))
        SF(d,open=blink(t+.3,1) if t<1.8 else kf(t,[(1.8,1),(2.05,1.7,'b')]),ps=kf(t,[(1.8,1),(2.05,.55)]),px=kf(t,[(1.65,0),(1.8,.8)]),smirk=1 if t<1.8 else 0,mo=kf(t,[(1.9,0),(2.1,.5)]),mr=.6,mw=.7,brow=kf(t,[(1.8,0),(2.05,1)]),sweat=kf(t,[(2.0,0),(2.2,1)]))
        for i,s in enumerate(S): s.pose(idle(put(ATT,loc=s.seat,yaw=180),t,i,.5))
    return u
@shot('s3c')
def _(c):
    d,a,p,S=room2(8); D=DUR['s3c']; p.pose(dict(loc=(0,60,-30))); d2=rel('s3c','d3')+.74
    def u(t,T):
        im=clamp(1-t/.25)+clamp(1-abs(t-d2)/.2); sx,sy=shake(t,.05*im+.012); aim(c,kf(t,[(0,(-1.6,9.4,4.4)),(.18,(-1.1,8.2,4.2),'o'),(d2,(-.9,7.9,4.2)),(d2+.12,(-.25,8.2,4.3),'o'),(D,(-.1,8.0,4.3))]),(kf(t,[(0,-.15),(d2,-.05),(d2+.12,.02,'o')])+sx,1.6,3.95+sy),28,f=2.4,focus=(0,1.8,4),roll=kf(t,[(0,-4),(.18,2,'b'),(d2,2),(d2+.1,-3,'b')]))
        y=kf(t,[(0,0),(.16,1,'b'),(.42,.55),(d2,.45),(d2+.14,1.25,'b'),(D,1.0)]); ax=a.seat[0]
        d.pose(dict(loc=(d.seat[0]-.10,d.seat[1]-.5,0),yaw=180+kf(t,[(0,20),(.15,40,'b')]),ut_p=lerp(14,-10,y),hy=8,hp=lerp(8,-6,y),fR=lerp(40,34,y),eR=lerp(30,64,y),oR=lerp(-14,16,y),fL=lerp(44,80,y),eL=lerp(20,30,y),oL=4,lfR=20,kR=26,lfL=-14,kL=12,loR=8,loL=8,bz=-.12+.12*y))
        SF(d,open=1.55,ps=.55,px=.5,ang=.6,brow=.3,smirk=0,sweat=1,sy=(t*1.3)%1,**talk('d3',T,1.0)); w=1-y*.85
        a.pose(dict(loc=(ax-.10,a.seat[1]-.5*w,0),yaw=180-12,bz=-.95*w,lfR=74*w,lfL=74*w,kR=80*w,kL=80*w,ut_p=lerp(6,30,w),fR=lerp(52,30,w),eR=30,oR=lerp(46,34,w),fL=30,oL=30,eL=50,hp=lerp(-8,8,w),hy=-20,hr=12*math.sin(t*22)*clamp(1-abs(t-.2)/.3)+8*(y-.5)))
        SF(a,open=kf(t,[(0,.4),(.15,1.4,'b')]),ps=.6,brow=.9,ang=-.5,mo=.35+.1*math.sin(t*30),mr=.5,mw=.8,curve=-.5,px=-.5,sweat=1)
        for i,s in enumerate(S): s.pose(idle(put(ATT,loc=s.seat,yaw=180),t,i,.5))
    return u
@shot('s3d')
def _(c):
    d,a,p,S=room2(0); D=DUR['s3d']; area('bk',(0,-6,8),(0,1,5),2,160,'c8d8ff')
    def u(t,T):
        r=kf(t,[(.22,0),(.55,1,'b')]); hcam(c,t,kf(t,[(0,(0,8.8,3.9)),(D,(0,8.2,4.0),'l')]),(0,1,kf(t,[(0,4.1),(.6,4.7)])),31,f=3.6,focus=(0,.8,4.5))
        p.pose(dict(loc=(0,.1,-3.4*(1-r)),yaw=180,ut_p=5,hp=8,fR=10,fL=10,oR=12,oL=12,eR=20,eL=20)); SF(p,open=.9,ang=1,brow=-.3,shade=.55,py=.5,curve=-.4)
        lk=kf(t,[(.72,0),(1.1,1)]); fz=clamp((t-.25)/.2); tr=math.sin(t*44)*fz
        d.pose(dict(loc=(1.6,1.9,0),yaw=192,fR=lerp(40,30,fz),eR=lerp(30,95,fz),fL=-16,eL=10,hy=kf(t,[(0,24),(.4,0),(.72,0),(1.2,44)]),hp=-12*lk,hr=.6*tr,ut_p=2,sq=1+.03*tr*0)); SF(d,open=kf(t,[(0,1.3),(.35,1.9,'b')]),ps=kf(t,[(0,.6),(.4,.38)]),px=kf(t,[(.4,0),(.7,.9)]),py=-.4*lk,brow=1.1,smirk=0,grit=kf(t,[(.2,0),(.4,.8)]),mo=0,sweat=1,sy=(t*.8)%1)
        a.pose(dict(loc=(-1.6,1.9,0),yaw=168,fR=30,eR=26,fL=lerp(40,30,fz),eL=lerp(30,95,fz),hy=kf(t,[(0,-24),(.4,0),(.72,0),(1.2,-44)]),hp=-12*lk,hr=-.6*tr,ut_p=2)); SF(a,open=kf(t,[(0,1.2),(.4,1.5,'b')]),ps=.45,px=kf(t,[(.4,0),(.7,-.9)]),py=-.4*lk,brow=1,ang=-.5,curve=-.8,sweat=1,sy=(t*.8+.4)%1)
    return u
@shot('s3e')
def _(c):
    d,a,p,S=room2(0); a.pose(dict(loc=(0,60,-30))); D=DUR['s3e']
    def u(t,T):
        sx,sy=shake(t,.05*clamp(1-abs(t-.16)/.2)+.008); aim(c,kf(t,[(0,(.4,10.5,4.4)),(.16,(1.0,7.3,4.9),'o'),(D,(1.05,6.7,4.95),'l')]),(.95+sx,1.5,5.05+sy),43,f=2.4,focus=(1.35,1.2,5),roll=kf(t,[(0,5),(.16,-6,'b'),(D,-8,'l')]))
        d.pose(dict(loc=(1.35,1.9,0),yaw=180,hp=-3,hr=1.4*math.sin(t*46),fR=40,eR=110,fL=40,eL=110,oR=0,oL=0,hs=1.02)); SF(d,open=kf(t,[(0,1.7),(.16,2.3,'b')]),ps=.26,brow=1.6,smirk=0,grit=0,mo=kf(t,[(0,.4),(.16,.55),(D,.6)]),mr=.0,mw=1.05,curve=-1,sweat=1,sy=(t*1.1)%1)
        p.pose(dict(loc=(-.75,-1.2,0),yaw=172,hp=9,hy=0,ut_p=6)); SF(p,open=.9,ang=1,brow=-.3,shade=.7,px=.6,py=.3)
    return u
# ================================================================ CENA 4 - sala 3
def room3(ns=8):
    classroom(3); S=[]; k=0; d=make_dec(); a=make_ami(); p=make_prof()
    for j,y in enumerate((.6,-3.6,-7.8)):
        for i,x in enumerate((-4.9,-1.7,1.7,4.9)):
            if j==0 and i==2: s=d
            elif j==0 and i==1: s=a
            elif k<ns: s=make_al(k); k+=1; S.append(s); s.face(TEX+f'al{int(s.name[2:])%8}_s.png')
            else: continue
            s.seat=(x+(.0 if j%2==0 else .5),y,0)
    return d,a,p,S
def dance(b):
    """b em batidas; passos simples que todos copiam"""
    K=[dict(fR=170,fL=170,oR=18,oL=18,eR=4,eL=4),dict(oR=88,oL=88,eR=4,eL=4,fR=0,fL=0),dict(fR=0,oR=165,fL=0,oL=24,eL=70,lt_r=-5,ut_r=-10),dict(fL=0,oL=165,fR=0,oR=24,eR=70,lt_r=5,ut_r=10),dict(fR=88,fL=88,oR=4,oL=4,eR=4,eL=4),dict(oR=88,oL=88,eR=90,eL=90,tR=-90,tL=-90)]
    i=int(math.floor(b)); f=b-i; w=ease(f/.5,'b'); r=mix(K[i%6],K[(i+1)%6],w); return add(r,bz=-.16*math.sin(math.pi*clamp(f/.5)),kR=10*math.sin(math.pi*clamp(f/.5)),kL=10*math.sin(math.pi*clamp(f/.5)),lfR=5*math.sin(math.pi*clamp(f/.5)),lfL=5*math.sin(math.pi*clamp(f/.5)))
def weird(t):
    s=math.sin; w=t*2*math.pi
    A=dict(fR=0,fL=0,oR=70+34*s(w*4.4),oL=70+34*s(w*4.4),eR=128,eL=128,tR=-90,tL=-90,hp=22*s(w*4.4),ut_p=14,lfR=max(0,s(w*2.2))*72,kR=max(0,s(w*2.2))*96,lfL=max(0,-s(w*2.2))*72,kL=max(0,-s(w*2.2))*96,bz=-.12+.16*abs(s(w*2.2)),spin=0)
    B=dict(fR=90,fL=-60,oR=20,oL=30,eR=0,eL=0,lfR=92,kR=8,ut_p=8,spin=t*900,hy=0,bz=.0)
    C=dict(oR=95+60*s(w*3),oL=95-60*s(w*3),eR=60,eL=60,tR=-90,tL=-90,lt_r=18*s(w*3),ut_r=-15*s(w*3),roll=10*s(w*3),hr=30*s(w*3),kR=20+18*s(w*3),kL=20-18*s(w*3),lfR=14,lfL=14,bz=-.18)
    return A,B,C
def stare(p,**k): SF(p,open=.95,ang=.2,**k)
@shot('s4a')
def _(c):
    d,a,p,S=room3(7); D=DUR['s4a']
    def u(t,T):
        b=t/.5+.0; aim(c,kf(t,[(0,(-3.4,-12.4,10.0)),(D,(1.6,-10.2,9.0),'io')]),kf(t,[(0,(.1,8,4.0)),(D,(0,8,5.0))]),31,roll=kf(t,[(0,4),(D,0)]))
        p.pose(put(dance(b),loc=(0,6.2,.5),yaw=0)); SF(p,open=.95,ang=.3)
        for i,s in enumerate(S+[d,a]): s.pose(put(dance(b-.10-.03*(i%3)),loc=s.seat,yaw=180))
        SF(d); SF(a)
    return u
@shot('s4a2')
def _(c):
    d,a,p,S=room3(8); D=DUR['s4a2']; p.pose(dict(loc=(0,60,-30)))
    def u(t,T):
        b=(t+DUR['s4a'])/.5; aim(c,kf(t,[(0,(-2.4,10.2-1.6,3.0)),(D,(1.4,8.4,4.4),'io')]),(0,.2,3.7),27.5,f=3.2,focus=(0,.6,4),roll=kf(t,[(0,-3),(D,2)]))
        for i,s in enumerate(S): s.pose(put(dance(b-.02*(i%3)),loc=s.seat,yaw=180))
        d.pose(put(dance(b-.06),loc=d.seat,yaw=180,hy=4)); SF(d,open=blink(t+.6,1),brow=.15)
        a.pose(put(dance(b-.26),loc=a.seat,yaw=180,hy=8*math.sin(t*9),hr=6*math.sin(t*7))); SF(a,open=1.05,curve=1,mo=.25,px=.5*math.sin(t*6),brow=.4)
    return u
@shot('s4b')
def _(c):
    d,a,p,S=room3(0); d.pose(dict(loc=(0,60,-30))); a.pose(dict(loc=(0,60,-30))); D=DUR['s4b']
    def u(t,T):
        A,B,C_=weird(t); a1=ease((t-.62)/.10); a2=ease((t-1.05)/.12); q=mix(A,B,a1); q=mix(q,C_,a2); q['spin']=(t-.62)*840*a1*(1-a2) if t<1.05 else 360*(1-a2)
        aim(c,kf(t,[(0,(.5,-3.8,3.6)),(.62,(.1,-3.0,3.8)),(1.05,(-.4,-3.6,4.0)),(D,(-.7,-2.6,4.2))]),(0,6.2,4.45),kf(t,[(0,35),(D,38)]),roll=kf(t,[(0,-5),(.6,4),(1.05,-4),(D,5)]),f=3,focus=(0,6,5))
        p.pose(put(q,loc=(0,6.2,.5),yaw=0)); SF(p,open=.95,ang=.2)
    return u
@shot('s4c')
def _(c):
    d,a,p,S=room3(8); p.pose(dict(loc=(0,60,-30))); D=DUR['s4c']; 
    def u(t,T):
        aim(c,kf(t,[(0,(1.2,8.4,3.6)),(D,(2.4,7.4,3.9),'io')]),kf(t,[(0,(1.4,.6,3.8)),(D,(1.7,.6,3.6))]),36,f=2.6,focus=(1.7,.6,4),roll=7*math.sin(t*5))
        A,B,C_=weird(t); 
        for i,s in enumerate(S): s.pose(put(A,loc=s.seat,yaw=180))
        a.pose(put(A,loc=a.seat,yaw=180,hy=-20)); SF(a,open=1.1,curve=1,mo=.4,px=-.4)
        w=.5+.9*t; sw=math.sin(t*11)*w; fall=ease((t-1.0)/.4,'i')
        d.pose(dict(loc=(d.seat[0]+.12*sw,d.seat[1],0),yaw=180,lfR=74+18*math.sin(t*9),kR=88,lfL=-6*sw,kL=10+8*abs(sw),roll=13*sw+30*fall,pitch=6*math.sin(t*8)*w,fR=0,fL=0,oR=95+58*math.sin(t*24),oL=95+58*math.sin(t*24+2.4),eR=20,eL=20,ut_r=-14*sw,hr=-12*sw,bz=.06*abs(sw)))
        SF(d,open=1.6+.2*math.sin(t*14),ps=.5,px=.5*math.sin(t*12),brow=1,smirk=0,mo=.65+.25*math.sin(t*17),mw=.8,mr=.3,sweat=1,sy=(t*1.4)%1)
    return u
@shot('s4d')
def _(c):
    d,a,p,S=room3(6); p.pose(dict(loc=(0,60,-30))); D=DUR['s4d']; Q=rel('s4d','d4')
    def u(t,T):
        hcam(c,t,kf(t,[(0,(.4,8.6,4.0)),(Q,(-.2,7.9,4.1)),(Q+.15,(.1,7.0,4.2),'o'),(D,(-.2,6.7,4.3))]),kf(t,[(0,(-.3,.6,3.9)),(D,(-.35,.6,4.1))]),29,f=2.4,focus=(0,1,4.2))
        l=math.sin(t*2*math.pi*6.2); lw=kf(t,[(0,1),(Q+.5,1),(Q+.95,0)]); fz=kf(t,[(Q+.9,0),(Q+1.15,1,'b')])
        q=mix(dict(ut_p=lerp(-10,16,.5+.5*math.sin(t*5)),hp=-14+5*l,bz=-.12+.05*l,kR=18,kL=18,lfR=12,lfL=12,fR=26,eR=112,oR=-20,fL=78,eL=6,oL=-22,hr=6*math.sin(t*6),hy=-20),dict(hy=0,hp=-2,fR=10,fL=14,eR=30,eL=36,oR=8,oL=8,ut_p=-4),1-lw)
        a.pose(put(q,loc=(-1.6,1.0,0),yaw=180)); lf=talk('a4',T,.95)
        if lw>.5: SF(a,open=0,curve=1,brow=.7,blush=.7,mo=max(.45,lf['mo'])*(.8+.2*l),mw=1.15,mr=0)
        else: SF(a,open=kf(t,[(Q+.8,.8),(Q+1.1,1.5,'b')]),ps=kf(t,[(Q+.9,1),(Q+1.1,.4)]),curve=-.7,brow=1.1,ang=-.6,sweat=fz,mo=0)
        k=kf(t,[(Q-.25,0),(Q,1,'b')]); el=kf(t,[(Q,0),(Q+.12,1,'b'),(Q+.35,.2),(Q+.62,0),(Q+.74,1,'b'),(Q+.95,.2)]); e2=kf(t,[(Q+1.0,0),(Q+1.25,1)])
        q=mix(put(weird(t)[2],hr=0,oL=164+8*math.sin(t*19),eL=30,lt_r=6*math.sin(t*9),ut_r=-8*math.sin(t*9)),dict(hy=34*(1-e2),hp=2,ut_y=16,fR=34,eR=100,oR=8,fL=30,eL=96,oL=14+34*el,ut_p=8,ut_r=-6*el),k); d.pose(put(q,loc=(1.5,1.0,0),yaw=180+8*k)); tk=talk('d4',T,.85) if t>Q else dict(mo=0,grit=.7)
        SF(d,open=1.45,ps=.6,px=.8*k*(1-e2),brow=.5,ang=.5*k,smirk=0,sweat=1,sy=(t*.9)%1,curve=-.6,**tk)
        for i,s in enumerate(S): s.pose(put(weird(t)[2],loc=s.seat,yaw=180) if t<Q+.8 else mix(put(weird(Q+.8)[2],loc=s.seat,yaw=180),put(ATT,loc=s.seat,yaw=180),ease((t-Q-.8)/.25)))
    return u
@shot('s4e')
def _(c):
    d,a,p,S=room3(0); d.pose(dict(loc=(0,60,-30))); a.pose(dict(loc=(0,60,-30))); D=DUR['s4e']; Ls=[(o,o.data.energy) for o in bpy.data.objects if o.type=='LIGHT']; rd=spot('rd',(0,2.0,10),(0,6.2,5),0,'ff2a18',40,.7,.3); W=bpy.context.scene.world.node_tree.nodes['Background']
    def u(t,T):
        dk=kf(t,[(.35,1),(.42,.25,'h'),(.50,.8,'h'),(.58,.16,'h'),(D,.10)]); 
        for o,e in Ls: o.data.energy=e*dk
        W.inputs[1].default_value=.35*dk; rd.data.energy=2600*(1-dk)
        aim(c,kf(t,[(0,(.2,-1.4,5.2)),(D,(0,2.2,6.3),'io')]),(0,6.2,kf(t,[(0,6.2),(D,6.85)])),44,f=1.8,focus=(0,5.4,6.6),roll=kf(t,[(0,0),(D,-5)]))
        q=seq(t,[(0,dict(oR=88,oL=70,eR=70,eL=40,tR=-90,ut_r=6,hr=12)),(.30,dict(oR=88,oL=70,eR=70,eL=40,tR=-90,ut_r=6,hr=12)),(.42,dict(oR=4,oL=4,eR=6,eL=6),'o'),(D,dict(oR=4,oL=4,eR=6,eL=6,hr=9,hp=6))]); p.pose(put(q,loc=(0,6.2,.5),yaw=0)); SF(p,open=kf(t,[(0,.95),(.42,1.12,'b')]),ps=.65,ang=.8,brow=-.2,shade=kf(t,[(.4,0),(D,.8)]),curve=kf(t,[(.9,-.2),(D,.35)]))
    return u
# ================================================================ CENA 5 - ultima sala
@shot('s5a')
def _(c):
    corridor(True); d=make_dec(); D=DUR['s5a']; b1=area('b1',(0,-9.6,8.6),(0,-9.6,0),1.4,420,'a8c4ff',3); b2=area('b2',(0,3,8.6),(0,3,0),1.4,300,'a8c4ff',3); area('rim',(0,14.4,4.5),(0,0,3),3.5,1000,'ff3018'); area('fil',(-2,-21,6),(0,-6,3),3,110,'7f9cff')
    h=make_ami(); h.hat.parent=None; h.hat.location=(1.75,-13.2,-.86*1.0); h.hat.rotation_euler=(R(6),R(9),R(35)); h.pose(dict(loc=(0,90,-40)))
    def u(t,T):
        fl=1 if (t%1.3)>.10 and not (.55<t%1.7<.62) else .12; b1.data.energy=420*fl; b2.data.energy=300*(1 if (t%.9)>.08 else .2)
        y=-10.2+2.9*t; hcam(c,t,kf(t,[(0,(1.5,-18.6,1.7)),(D,(.5,-13.2,3.4),'io')]),kf(t,[(0,(.1,2,3.6)),(D,(0,8,4.3))]),32,f=3.2,focus=(0,y,3.5))
        p=walk(t*.72,.62,.35); d.pose(put(add(p,hy=26*n1(t*1.6,2),hp=4,ut_p=7,eR=26,eL=26,fR=8,fL=8),loc=(-.15,y,0),yaw=180)); SF(d,smirk=0)
    return u
def roomx():
    classroom('x'); d=make_dec(); p=make_prof(); area('top',(0,7.0,10.2),(0,8,2),2.0,240,'9fb6ff'); area('bfill',(0,3,9),(0,10,5),4,120,'b8c8ff'); return d,p
@shot('s5b')
def _(c):
    d,p=roomx(); D=DUR['s5b']; area('dr',(6,-9,6),(1,0,3),3,260,'6f8cff')
    def u(t,T):
        hcam(c,t,kf(t,[(0,(0,-1.0,8.4)),(.45,(0,-1.4,8.4)),(D,(1.3,-8.8,7.4),'io')]),kf(t,[(0,(0,10,7.7)),(.45,(0,10,7.6)),(D,(.3,10,5.0),'io')]),31)
        p.pose(dict(loc=(0,7.2,0),yaw=180,oR=3,oL=3,eR=3,eL=3,hr=1.2*n1(t,2))); 
        x=kf(t,[(.8,8.4),(D,3.3,'l')]); d.pose(put(walk(t*.9,.5,.2),loc=(x,-1.6,0),yaw=-112,hy=-34,hp=10,ut_p=8,fR=16,fL=16,eR=50,eL=50)); SF(d,smirk=0)
    return u
SNEAK=dict(ut_p=16,hp=6,fL=112,eL=96,oL=-14,tL=20,fR=30,eR=70,oR=18)
@shot('s5c')
def _(c):
    d,p=roomx(); D=DUR['s5c']; area('ky',(3,-6,7),(0,1,4),2.5,260,'c8d4ff'); area('rm',(-6,5,7),(0,1,4),2,220,'5f7cff')
    def u(t,T):
        x=lerp(2.9,-.5,t/D); hcam(c,t,(x-1.5+.8*t,-6.3,3.6),(x-.1,2,3.9),36,f=2.2,focus=(x,.8,4))
        w=walk(t*1.05,.75,0); w=add(w,lfR=20*max(0,math.sin(2*math.pi*t*1.05)),kR=26*max(0,math.sin(2*math.pi*t*1.05)),lfL=20*max(0,-math.sin(2*math.pi*t*1.05)),kL=26*max(0,-math.sin(2*math.pi*t*1.05)))
        q=put(w,loc=(x,.8,0),yaw=-62,ut_p=16,hp=2+4*math.sin(t*6),hy=34,hr=2*math.sin(t*38)*.5,fR=104,eR=100,oR=-6,tR=0,fL=26,eL=70,oL=18); d.pose(q)
        SF(d,open=1.35,ps=.6,px=kf(t,[(0,.5),(.7,.6),(.9,-.8),(1.15,-.8),(1.3,.6)]),brow=.9,ang=-.3,smirk=0,grit=.75,sweat=1,sy=(t*.8)%1)
        p.pose(dict(loc=(-2.6,7.2,0),yaw=180,oR=3,oL=3))
    return u
@shot('s5d')
def _(c):
    d,p=roomx(); D=DUR['s5d']; d.pose(dict(loc=(0,60,-30))); area('rm',(-5,9,8.5),(0,7,6),1.5,190,'6f8cff'); area('r2',(4.5,9.2,7),(0,7,6),1.0,70,'ff4a30')
    def u(t,T):
        hcam(c,t,kf(t,[(0,(1.3,.4,5.2)),(D,(.7,2.5,5.9),'io')]),(0,7.2,6.1),42,f=2,focus=(0,6.6,6.3)); p.pose(dict(loc=(0,7.2,0),yaw=180,oR=3,oL=3,eR=3,eL=3,hr=kf(t,[(0,0),(.9,0),(D,11,'io')]),ut_p=.8*math.sin(t*2.6)))
    return u
@shot('s5e')
def _(c):
    d,p=roomx(); p.pose(dict(loc=(0,60,-30))); D=DUR['s5e']; area('ky',(-3,-4,7),(0,1,5),1.8,170,'d8e0ff'); area('rm',(5,4,7),(0,1,5),1.5,150,'ff5a3a'); area('r3',(-5,4,6),(0,1,5),1.5,120,'5f7cff')
    def u(t,T):
        hcam(c,t,kf(t,[(0,(-.35,-5.6,4.7)),(D,(-.1,-3.7,5.0),'io')]),(0,1,5.0),44,f=1.7,focus=(0,.2,5)); tr=math.sin(t*46)
        d.pose(dict(loc=(0,.8,0),yaw=-14,hr=.9*tr,hy=kf(t,[(0,10),(1.0,8),(D,16)]),ut_r=.35*tr,fR=kf(t,[(0,104),(.35,60)]),eR=110,oR=-4,fL=48,eL=112,oL=-2,ut_p=4)); SF(d,open=1.6,ps=.42,px=kf(t,[(0,-.7),(.55,-.7),(.7,.2),(1.0,.2),(1.15,.85)]),brow=1.1,ang=-.4,smirk=0,grit=.85,sweat=1,sy=(t*.7)%1)
    return u
@shot('s5f')
def _(c):
    d,p=roomx(); D=DUR['s5f']; d.pose(dict(loc=(0,60,-30))); area('rm',(-5,9,8.5),(0,7,6),1.5,200,'6f8cff'); area('r2',(4.5,9.2,7),(0,7,6),1.0,120,'ff4a30')
    def u(t,T):
        aim(c,kf(t,[(0,(.7,2.5,5.9)),(D,(.25,3.9,6.3),'l')]),(0,7.2,6.35),44,f=2,focus=(0,6.6,6.4),roll=kf(t,[(0,0),(D,7)])); w=kf(t,[(.10,0),(D,1,'io')]); st=round(w*9)/9; w=.45*w+.55*st
        p.pose(dict(loc=(0,7.2,0),yaw=180,oR=3,oL=3,eR=3,eL=3,hr=11*(1-w),hy=-100*w)); SF(p,open=1.45,ps=.5,red=1,grin=.9,shade=.75,px=-.3)
    return u
# ================================================================ CENA 6
@shot('s6a')
def _(c):
    d,p=roomx(); p.pose(dict(loc=(0,60,-30))); D=DUR['s6a']; area('ky',(-1.5,-5,6.5),(0,1,5),1.6,190,'ffe0d8'); area('rm',(5,4,7),(0,1,5),1.5,220,'ff3a20'); area('r3',(-5,4,6),(0,1,5),1.5,160,'5f7cff')
    def u(t,T):
        sx,sy=shake(t,.035*clamp(1-abs(t-.34)/.25)); aim(c,kf(t,[(0,(-.1,-3.7,5.0)),(.26,(-.1,-3.6,5.0)),(.36,(0,-2.35,5.0),'o'),(D,(0,-2.15,5.0),'l')]),(sx,1,5.02+sy),46,f=2.2,focus=(0,.1,5),roll=kf(t,[(.26,0),(.36,5,'b'),(D,6)]))
        d.pose(dict(loc=(0,.8,0),yaw=kf(t,[(0,-14),(.3,0,'o')]),hy=kf(t,[(0,16),(.3,0,'o')]),fR=50,eR=112,fL=48,eL=112,oR=0,oL=0,hs=1+.05*clamp(1-abs(t-.36)/.12))); SF(d,open=kf(t,[(0,1.5),(.26,1.5),(.36,2.35,'b')]),ps=kf(t,[(0,.42),(.26,.42),(.36,.2)]),px=kf(t,[(0,.85),(.28,0)]),brow=kf(t,[(.2,1),(.36,1.7,'b')]),smirk=0,grit=.85 if t<.3 else 0,mo=kf(t,[(.28,0),(.38,.8,'b')]),mr=.5,mw=.75,sweat=1,sy=(t*.5)%1)
    return u
@shot('s6b')
def _(c):
    d,p=roomx(); d.pose(dict(loc=(0,60,-30))); D=DUR['s6b']; k1=area('ky',(0,1.2,3.0),(0,7,6.3),1.2,170,'ffc49a'); area('rm',(-5,9,8.5),(0,7,6),1.5,230,'6f8cff'); area('r2',(5,9,7),(0,7,6),1.2,210,'ff2a18'); fl=area('fl',(-8,2,8),(0,7,5),3,0,'cfe0ff')
    def u(t,T):
        x=T-LN['p6']; fl.data.energy=2600*(clamp(1-abs(t-.08)/.07)+.7*clamp(1-abs(t-.24)/.06)); zz=D-.42
        sx,sy=shake(t,.03*clamp((t-zz)/.1)); aim(c,kf(t,[(0,(.5,1.6,5.6)),(zz,(.15,3.0,6.2),'l'),(D,(0,5.15,6.5),'i')]),(.16+sx,7.2,kf(t,[(0,6.1),(zz,6.4),(D,6.55)])+sy),kf(t,[(0,40),(zz,43),(D,38)]),f=2.6,focus=(0,6.45,6.45),roll=kf(t,[(0,-4),(zz,3,'l'),(D,-6)]))
        E=talk('p6',T,1.0)['mo']; p.pose(dict(loc=(0,7.2,0),yaw=180,oR=3,oL=3,eR=3,eL=3,hy=180,hr=kf(t,[(0,-6),(1.2,5),(2.4,-4),(zz,9),(D,9)]),hp=-2-5*E,hs=1+.03*E)); SF(p,open=1.5+.15*E,ps=kf(t,[(0,.55),(zz,.42)]),red=1,grin=.55+.45*E+(.1 if t>zz else 0),shade=.8,brow=.6)
    return u
@shot('s6c')
def _(c):
    d,p=roomx(); p.pose(dict(loc=(0,60,-30))); D=DUR['s6c']; area('pt',(0,-6,10.0),(0,-13,5),4.5,820,'ffd8a8'); area('pr',(6,-8,3),(1,-13,4),2,120,'ff4a30'); area('bk',(-4,0,7),(0,-6,4),2,140,'6f8cff')
    def u(t,T):
        aim(c,kf(t,[(0,(-1.7,1.8,6.2)),(.85,(-1.2,-2.2,5.4),'io'),(1.35,(.2,-3.9,4.4)),(1.62,(1.45,-7.6,4.1),'o'),(D,(1.5,-8.1,4.0),'l')]),kf(t,[(0,(0,-13,5.5)),(.85,(-.2,-13,4.9)),(1.35,(.2,-13,4.0)),(1.62,(1.6,-13,3.75),'o'),(D,(1.6,-13,3.7))]),kf(t,[(0,33),(D,36)]),roll=kf(t,[(0,-3),(1.35,1),(1.62,-3,'b')]))
        d.pose(dict(loc=(kf(t,[(0,.4),(1.2,4.6)]),kf(t,[(0,-5.0),(D,-5.4)]),0),yaw=6,ut_p=kf(t,[(0,0),(.4,-8,'b')]),fR=kf(t,[(0,6),(.5,40,'b')]),fL=kf(t,[(0,6),(.5,40,'b')]),oR=20,oL=20,eR=60,eL=60,hp=-10,hy=-8+10*n1(t*2,1),hr=.8*math.sin(t*42))); SF(d,smirk=0)
    return u
@shot('s6d')
def _(c):
    X=exterior(True); p=make_prof(); D=DUR['s6d']; W=X['wins']; p.pose(dict(loc=(0,60,-30))); mid=[w for w in W if w[1]==0][0]; oth=[w for w in W if w[1]!=0]; oth.sort(key=lambda w:(-abs(w[1]),w[2])); SF(p,open=1.5,ps=.75,red=1,grin=1,shade=.95,brow=.5)
    gm=mid[0]; b=gm.node_tree.nodes['Principled BSDF']; sil=mat('sil','060407',.9); lm=bpy.data.materials['lpl']; LP=[o for o in bpy.data.objects if o.name.startswith('lpp')]; pe=[(o,o.data.energy) for o in LP]; eg=bpy.data.materials['eglass']
    # silhueta com olhos acesos na janela central
    e=empty('sl',None,(0,18.70,12.2)); rbox('sb',1.9,.05,1.7,sil,e,(0,0,.35),b=.02,c=.02); rbox('sh',1.15,.05,1.25,sil,e,(0,-.01,1.75),b=.02,c=.02)
    ey=mat('eyg','ff3a18',.4,emit=30); 
    for s in(-1,1): ball('ey',.13,.05,.13,ey,e,(s*.26,-.06,1.85),n=14,k=8)
    obj('gr',[(-.42,-.07,1.50),(0,-.07,1.32),(.42,-.07,1.50),(0,-.07,1.18)],[(0,3,2,1)],ey,e,None,0)
    def u(t,T):
        aim(c,kf(t,[(0,(1.4,-25,5.6)),(D,(.1,-3.0,14.4),'io')]),kf(t,[(0,(0,20,9.6)),(D,(0,20,13.4),'io')]),kf(t,[(0,34),(D,40)]))
        n=len(oth); off=.45; st=.95/n
        for i,w in enumerate(oth): w[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=3 if t<off+i*st else .0
        l=1 if t<off+1.0 else 0; lm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=9*l; eg.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=3*l
        for o,en in pe: o.data.energy=en*l
        m=1 if t<2.05 else 0; b.inputs['Emission Strength'].default_value=3*m; bpy.data.materials['T_sign'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.12*l; ey.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=30 if t<2.28 else 0; e.scale=(1,1,1) if t>.9 else (1e-3,)*3
    return u
