from lib import *
def T(n,**k): return mat('T_'+n,'fff',k.pop('rough',.6),tex=n+'.png',**k)
def desk(x,y,yaw=0,col='d9a866',book=None,seed=0):
    e=empty('desk',None,(x,y,0)); e.rotation_euler=(0,0,R(yaw)); w=mat('dk_'+col,col,.45); g=mat('metal','8d939c',.35,metal=.6)
    rbox('dt',2.3,1.35,.14,w,e,(0,0,1.95),b=.04,c=.08); rbox('dt2',2.1,1.15,.22,mat('dk_in','6f7680',.6),e,(0,.02,1.76),b=.02,c=.04)
    for sx in(-1,1):
        for sy in(-1,1): cyl('dl',.055,1.7,g,e,(sx*1.0,sy*.52,.88),n=8)
        rbox('df',.07,1.15,.07,g,e,(sx*1.0,0,.12),b=.01,c=.01)
    if book:
        rr=random.Random(seed); rbox('bk',.62,.46,.10,mat('bk_'+book,book,.6),e,(-.55+rr.random()*.3,.1,2.07),(0,0,rr.uniform(-25,25)),b=.015,c=.015); rbox('pp',.55,.75,.015,mat('paper','fbfbf6',.8),e,(.35,.0,2.03),(0,0,rr.uniform(-14,14)),b=.004,c=.004); cyl('pen',.03,.5,mat('pen','f2b21c',.4),e,(.72,.05,2.06),(90,0,20+rr.random()*30),n=6)
    return e
def chair(x,y,yaw=0,col='3a7bd5'):
    e=empty('chair',None,(x,y,0)); e.rotation_euler=(0,0,R(yaw)); c=mat('ch_'+col,col,.4); g=mat('metal','8d939c',.35,metal=.6)
    rbox('cs',1.45,1.3,.12,c,e,(0,0,.74),b=.05,c=.14); rbox('cb',1.45,.12,1.0,c,e,(0,.66,1.75),(-6,0,0),b=.05,c=.05)
    for sx in(-1,1):
        rbox('cl',.07,.07,2.1,g,e,(sx*.58,.60,1.05),b=.01,c=.01); rbox('cf',.07,.07,.74,g,e,(sx*.58,-.5,.37),b=.01,c=.01)
    return e
def shelf(x,y,yaw=0,seed=1,w=3.2,h=5.2):
    e=empty('shelf',None,(x,y,0)); e.rotation_euler=(0,0,R(yaw)); m=mat('shelf','8a5a34',.55); rr=random.Random(seed)
    for sx in(-1,1): rbox('s',.14,1.0,h,m,e,(sx*w/2,0,h/2),b=.02,c=.02)
    quad('sb',w,h,mat('shelfb','5f3b20',.7),e,(0,.45,h/2))
    n=4
    for k in range(n+1): rbox('sh',w,1.0,.12,m,e,(0,0,.06+k*(h-.12)/n),b=.02,c=.02)
    cs=['d23a3a','2f7fd0','2fa866','f2b21c','8e4fd0','e07a22','19a08c','f4f0e2']
    for k in range(n):
        xx=-w/2+.2
        while xx<w/2-.35:
            bw=rr.uniform(.13,.26); bh=rr.uniform(.72,.98)
            if rr.random()<.88: co=rr.choice(cs); rbox('b',bw,.62,bh,mat('book_'+co,co,.6),e,(xx+bw/2,-.08,.12+k*(h-.12)/n+bh/2),(0,rr.choice([0,0,0,5]),0),b=.015,c=.015,seg=1,n=2)
            xx+=bw+.02
def plant(x,y,s=1):
    e=empty('plant',None,(x,y,0)); e.scale=(s,)*3; cyl('pt',.42,.8,mat('pot','c96a3c',.6),e,(0,0,.4),r2=.56,n=16)
    rr=random.Random(int(x*7+y*3)); g=mat('leaf','3f9a45',.5); g2=mat('leaf2','5cb858',.5)
    for i in range(9):
        a=i*40+rr.uniform(-10,10); t=rr.uniform(18,48); o=ball('lf',.16,.30,.75,g if i%2 else g2,e,(math.cos(R(a))*.25,math.sin(R(a))*.25,1.35+rr.uniform(0,.35)),n=8,k=6); o.rotation_euler=(R(-t*math.sin(R(a))),R(t*math.cos(R(a))),0)
def frame(tex,w,h,loc,rot=(0,0,0),fc='f4f0e6',t=.10,emit=0):
    e=empty('fr',None,loc); e.rotation_euler=[R(a) for a in rot]; m=mat('frm_'+fc,fc,.5)
    rbox('fb',w+2*t,.08,h+2*t,m,e,(0,.03,0),b=.02,c=.02); quad('fq',w,h,T(tex,emit=emit) if emit else T(tex),e,(0,-.02,0)); return e
def win_wall(x,y0,y1,H,m,wins,sill=2.6,top=8.0,t=.35,frame_col='ffffff',glass=None,face=1):
    """parede paralela ao eixo Y com janelas vazadas; face=+1 olha para +X"""
    ys=[y0]+[v for a,b in wins for v in(a,b)]+[y1]; segs=[]
    for i in range(0,len(ys),2): segs.append((ys[i],ys[i+1],0,H))
    for a,b in wins: segs+= [(a,b,0,sill),(a,b,top,H)]
    for a,b,z0,z1 in segs:
        if b-a>.01: rbox('ww',t,b-a,z1-z0,m,None,(x-face*t/2,(a+b)/2,(z0+z1)/2),b=.005,c=.005,seg=1,n=2)
    f=mat('wfr_'+frame_col,frame_col,.45)
    for a,b in wins:
        c=(a+b)/2
        for (yy,zz,sy,sz) in((c,sill+.08,b-a+.3,.18),(c,top-.05,b-a+.2,.16),(a+.05,(sill+top)/2,.16,top-sill),(b-.05,(sill+top)/2,.16,top-sill),(c,(sill+top)/2,.10,top-sill),(c,(sill+top)/2,b-a,.10)): rbox('wf',t+.12,sy,sz,f,None,(x-face*t/2,yy,zz),b=.02,c=.02,seg=1,n=2)
def disc_clock(loc,r):
    x,y,z=loc; cyl('ck',r,.3,mat('ckr','3a3f4c',.4),None,(x,y,z),(90,0,0),n=36); n=36
    V=[(x+math.cos(2*math.pi*i/n)*r*.88,y-.16,z+math.sin(2*math.pi*i/n)*r*.88) for i in range(n)]; U=[(.5+.5*math.cos(2*math.pi*i/n),.5+.5*math.sin(2*math.pi*i/n)) for i in range(n)]
    obj('ckf',V,[tuple(range(n))],mat('clockf','fff',.4,tex='clock.png'),None,lambda f,l,v,me:U[v],0)
def stage3():
    Y1=10
    world('5a3aa0',.35)
    for i in range(24): cyl('ct',.42,10.6,mat('ct%d'%(i%2),['c0203a','a81a32'][i%2],.7),None,(-8.8+i*.765,Y1-.35-.12*(i%2),5.4),n=10,b=.01)
    cyl('stg',4.2,.5,mat('stg','f4e7c8',.35),None,(0,6.2,.25),n=48); cyl('stg2',4.28,.14,mat('stgl','ffd23d',.4,emit=5),None,(0,6.2,.30),n=48)
    for s in(-1,1):
        rbox('spk',1.9,1.5,4.2,mat('spk','1b1b22',.5),None,(s*7.4,8.2,2.1),b=.08,c=.1)
        for z,r in((1.3,.62),(2.9,.42)): cyl('spc',r,.12,mat('spc','3d3d48',.4),None,(s*7.4,7.4,z),(90,0,0),n=24); cyl('spd',r*.4,.16,mat('spd','9aa0b0',.3,metal=.6),None,(s*7.4,7.38,z),(90,0,0),n=16)
        for k,c in enumerate(('37e0ff','ff4fb0','ffe04a')): rbox('neo',.10,20,.14,mat('neo'+c,c,.4,emit=6),None,(s*8.9,-1.5,3.4+k*1.7),b=.03,c=.03)
        for yy in(-8,-3,2): frame('poster%d'%((yy+8)//5),2.0,2.67,(s*8.85,yy,9.0-.4),(0,0,-90*-s),'ffd23d',.08) if False else None
    ball('disco',.8,.8,.8,mat('disco','e8ecf4',.12,metal=1),None,(-5.8,4.5,9.2),n=22,k=12); cyl('dsc',.03,1.0,mat('spk','1b1b22',.5),None,(-5.8,4.5,10.3),n=6)
    area('k3',(0,-2,10),(0,3,2),6,900,'fff2e0'); area('k4',(0,3,8.6),(0,-6,2),5,520,'ffe8ff')
    for x,c in((-6,'ff3fa0'),(6,'30b8ff'),(-3,'ffd040'),(3,'7a5cff')): spot('sp',(x,1,10.2),(x*.3,5.5,0),2600,c,46,.6,.4)
def portraits():
    Y=-13
    P=[(-5.6,7.4,0),(-2.8,7.7,1),(0,7.4,2),(2.8,7.7,3),(5.6,7.4,4),(-4.2,3.7,5),(-1.35,3.9,6),(1.6,3.9,7)]
    for x,z,i in P: 
        frame(f'ret{i}',2.0,2.5,(x,Y+.12,z),(0,0,180),'8a6a2c',.14); quad('nm',1.7,.40,T(f'nome{i}'),None,(x,Y+.16,z-1.68),(0,0,180))
def bell_set():
    world('ffffff',.6); wall('w',(-8,1),(8,1),-6,10,T('brick',rough=.85,bump=.3),uv=5)
    e=empty('bell',None,(0,.7,3)); r=mat('bellr','e02a22',.22,metal=.35,spec=.7,coat=.4)
    b=ball('bl',1.25,1.25,.75,r,e,(0,0,0),n=36,k=12,z0=0); b.rotation_euler=(R(90),0,0); cyl('brim',1.32,.12,r,e,(0,0,0),(90,0,0),n=36); cyl('bcap',.16,.2,mat('gold','d8b25a',.25,metal=.9),e,(0,-.78,0),(90,0,0),n=16)
    rbox('bbx',1.1,.6,1.0,mat('stone','efe6d2',.6),None,(0,.75,1.05),b=.06,c=.08); h=empty('ham',None,(0,.3,1.5)); cyl('hs',.05,.6,mat('metal','8d939c',.35,metal=.6),h,(0,0,.2),n=8); ball('hb',.17,.17,.17,mat('gold','d8b25a',.25,metal=.9),h,(0,0,.45),n=12,k=8)
    area('k',(-3,-5,7),(0,1,3),3,420,'fff0d8'); area('f',(4,-4,2),(0,1,3),3,120,'cfe0ff'); return e,h
def warn_sign(x,y,yaw=0):
    e=empty('wrn',None,(x,y,0)); e.rotation_euler=(0,0,R(yaw)); m=mat('wd','8a5a34',.6)
    for s in(-1,1): rbox('wp',.2,.2,3.4,m,e,(s*1.35,.05,1.7),b=.03,c=.03)
    rbox('wbd',3.9,.16,1.55,m,e,(0,-.08,3.0),b=.04,c=.04); quad('wq',3.6,1.06*1.2,T('warn'),e,(0,-.18,3.0))
def classroom(kind):
    """parede do quadro em y=+10 (voltada para -Y). kind: 1,2,3,'x'"""
    H=10.8; X=9; Y0=-13; Y1=10
    cfg={1:dict(wall='f3d9a4',low='e59a4c',floor='wood',trim='ffffff',sun=5.0,sc='ffe2b0',ceil='fbf4e4',key=520),
         2:dict(wall='b9d6f2',low='5b7fd6',floor='tile',trim='ffffff',sun=4.5,sc='fff0d0',ceil='f4f8ff',key=560),
         3:dict(wall='6a4bb0',low='3f2a86',floor='tile_dance',trim='ffd23d',sun=0,sc='ffffff',ceil='4a3590',key=300),
         'x':dict(wall='4a5560',low='2c343c',floor='tile_dark',trim='20262c',sun=2.2,sc='7f9cff',ceil='2a3036',key=0)}[kind]
    wm=mat('wall_%s'%kind,cfg['wall'],.8); lm=mat('low_%s'%kind,cfg['low'],.6); tr=mat('trim_%s'%kind,cfg['trim'],.5); cm=mat('ceil_%s'%kind,cfg['ceil'],.9)
    slab('floor',-X,X,Y0,Y1,0,T(cfg['floor'],rough=.28 if kind!=1 else .35,spec=.5),uv=7.0 if kind!=3 else 8.0)
    o=slab('ceil',-X,X,Y0,Y1,H,cm)
    for bx in range(-2,3): rbox('beam',.25,Y1-Y0,.25,tr if kind!='x' else cm,None,(bx*3.6,(Y0+Y1)/2,H-.1),b=.02,c=.02,seg=1,n=2)
    # parede do quadro, fundo, direita
    for (a,b) in(((-X,Y1),(X,Y1)),((X,Y1),(X,Y0)),((X,Y0),(-X,Y0))):
        wall('w',a,b,2.4,H,wm); wall('wl',a,b,0,2.4,lm)
    for (loc,sx,sy) in(((0,Y1-.06,2.4),2*X,.12),((X-.06,(Y0+Y1)/2,2.4),.12,Y1-Y0),((0,Y0+.06,2.4),2*X,.12),((0,Y1-.06,.18),2*X,.14),((X-.06,(Y0+Y1)/2,.18),.14,Y1-Y0),((0,Y0+.06,.18),2*X,.14),((0,Y1-.1,H-.25),2*X,.2),((X-.1,(Y0+Y1)/2,H-.25),.2,Y1-Y0)):
        rbox('tr',sx,sy,.20 if loc[2]>1 else .36,tr,None,loc,b=.02,c=.02,seg=1,n=2)
    wins=[(-11.2,-7.6),(-5.6,-2.0),(0,3.6),(5.4,8.8)]
    if kind==3:
        for (a,b) in(((-X,Y0),(-X,Y1)),): wall('w',a,b,2.4,H,wm); wall('wl',a,b,0,2.4,lm)
    else:
        win_wall(-X,Y0,Y1,H,wm,wins); 
        if kind=='x': world('2a3a80',.9)
        else: world('9fd0ff',1.1)
        if cfg['sun']: sun((0,58,14) if kind!='x' else (0,52,10),cfg['sun'],cfg['sc'],1.5) .rotation_euler=(0,R(-(58 if kind!='x' else 50)),R(-12))
        cu=mat('curt_%s'%kind,{1:'e4574c',2:'f2b21c','x':'39202a'}[kind],.8)
        for a,b in wins:
            for q in(a-.25,b+.25):
                for k in range(4): cyl('cur',.13,6.0,cu,None,(-X+.35+.05*(k%2),q-.3+k*.2,5.4),n=8,b=.01)
            cyl('rod',.05,b-a+1.6,mat('rod','caa14a',.3,metal=.8),None,(-X+.35,(a+b)/2,8.45),(90,0,0),n=8)
            if kind!='x': area('wa',(-X+.6,(a+b)/2,5.4),(0,(a+b)/2,3.6),3.2,150,'dcefff',5.0)
            else: area('wa',(-X+.6,(a+b)/2,5.4),(0,(a+b)/2,2.6),3.2,170,'6f8cff',5.0)
    # porta
    dm=mat('door','b5713a',.5); rbox('door',.14,3.4,7.0,dm,None,(X-.05,-9.6,3.5),b=.03,c=.03); rbox('dfr',.22,3.9,7.35,tr,None,(X+.02,-9.6,3.6),b=.03,c=.03); ball('knob',.13,.13,.13,mat('gold','d8b25a',.25,metal=.9),None,(X-.28,-8.4,3.3),n=12,k=6)
    # luminarias
    em={1:3.0,2:3.2,3:.0,'x':0}[kind]
    for (lx,ly) in((-4,4),(4,4),(-4,-3),(4,-3),(-4,-9),(4,-9)):
        rbox('lum',1.2,3.6,.18,mat('lumb','e8e8e8',.5),None,(lx,ly,H-.42),b=.03,c=.03); quad('lq',1.0,3.4,mat('lum_%s'%kind,'fff6e0',.5,emit=em) if em else mat('lum_off','8a8f96',.5),None,(lx,ly,H-.53),(-90,0,0))
        if em: area('la',(lx,ly,H-.6),(lx,ly,0),2.0,cfg['key'],'fff1dc',3.4)
    # quadro negro
    if kind!=3:
        bt={1:'board1',2:'board2','x':'board5'}[kind]
        bz=5.0 if kind!='x' else 7.2; rbox('bfr',10.4,.16,5.4,mat('bfrm','a8703c' if kind!='x' else '4a3322',.5),None,(0,Y1-.12,bz),b=.05,c=.05); quad('bq',9.9,4.95,T(bt,rough=.8) if kind!='x' else T(bt,rough=.8,emit=.32),None,(0,Y1-.24,bz)); rbox('btr',9.9,.35,.10,mat('bfrm','a8703c',.5),None,(0,Y1-.36,bz-2.62),b=.02,c=.02)
        for k,co in enumerate(('ffffff','ffe27a','ff9a9a')): cyl('chk',.045,.4,mat('chk'+co,co,.9),None,(-2+k*.6,Y1-.38,bz-2.52),(0,90,10*k),n=8)
        rbox('ers',.6,.24,.2,mat('ers','44464e',.8),None,(2.6,Y1-.38,bz-2.46),b=.03,c=.03)
    if kind==3: stage3()
    if kind in(1,2,3): frame(f'regra{kind}',5.9,3.8,(0,Y1-.5,9.3-.35) if kind!=3 else (0,Y1-1.0,8.6),(6,0,0),'7a4a22',.12)
    if kind==3: return cfg
    if kind=='x':
        portraits(); desk(-7.2,6.5,20,'5c4a3a'); return cfg
    disc_clock((-6.7,Y1-.12,8.6),.95)
    ball('gl',.7,.7,.7,mat('globe','3a8fe0',.35),None,(7.0,7.4,3.55),n=20,k=10); cyl('gls',.1,.6,mat('gold','d8b25a',.25,metal=.9),None,(7.0,7.4,2.7),n=10)
    rbox('td',4.2,1.9,.18,mat('tdt','9c5f30',.4),None,(6.2,7.2,2.42),b=.04,c=.06); rbox('tdb',3.8,1.6,2.3,mat('tdb','7d4a24',.5),None,(6.2,7.3,1.15),b=.04,c=.04)
    for i,(yy,co) in enumerate(((5.9,'d23a3a'),(6.2,'2fa866'))): rbox('tb',.9,.7,.16,mat('book_'+co,co,.6),None,(5.2,7.2,2.6+i*.16),(0,0,i*14),b=.02,c=.02)
    cyl('mug',.17,.38,mat('mug','e8e8ee',.4),None,(6.1,6.7,2.72),n=12); ball('apple',.19,.19,.18,mat('apple','d82a2a',.3),None,(4.8,6.8,2.71),n=12,k=6) if False else ball('apple',.19,.19,.18,mat('apple','d82a2a',.3),None,(5.4,6.6,2.70),n=12,k=6)
    # mural parede direita
    for i,(yy,zz) in enumerate(((5.6,5.6),(3.0,5.2),(.4,5.7),(-2.4,5.2),(-5.2,5.6))): frame(f'poster{i}',2.0,2.67,(X-.1,yy,zz),(0,0,90),'ffffff',.08)
    shelf(X-.7,1.8,90,3); shelf(X-.7,-2.2,90,5); plant(-7.9,8.6,1.35); plant(8.0,-6.6,1.2)
    for i,xx in enumerate((-6,-2.2,1.8,5.6)): frame(f'poster{(i+2)%6}',2.2,2.93,(xx,Y0+.1,5.6),(0,0,180),'ffd23d' if i%2 else 'ffffff',.08)
    rbox('ltb',3.2,.7,2.2,mat('lkr','4a8fd8',.4),None,(-6.4,Y0+.5,1.1),b=.03,c=.03); 
    return cfg
def locker_row(x,y0,n,face,cols=('2f6fc4','2a63b2')):
    w=1.15; g=mat('lk_h','c8ccd4',.3,metal=.7)
    for i in range(n):
        y=y0+(i+.5)*w; m=mat('lk_'+cols[i%2],cols[i%2],.35,spec=.5); rbox('lk',.9,w-.03,5.6,m,None,(x,y,2.95),b=.03,c=.03,seg=2,n=2)
        fx=x+face*.46
        rbox('lkd',.05,w-.17,2.55,m,None,(fx,y,4.28),b=.02,c=.03,seg=2,n=2); rbox('lkd2',.05,w-.17,2.55,m,None,(fx,y,1.6),b=.02,c=.03,seg=2,n=2)
        for z in(4.9,4.75,4.6,2.25,2.1,1.95): rbox('lv',.03,.5,.045,mat('lkdark','173a68',.6),None,(fx+face*.03,y,z),b=.004,c=.004,seg=1,n=2)
        for z in(4.0,1.35): rbox('lh',.07,.08,.26,g,None,(fx+face*.05,y+.32,z),b=.01,c=.01,seg=1,n=2)
def corridor(dark=False):
    X=4.6; H=9; Y0=-34; Y1=16
    world('0a1030',.10) if dark else world('ffffff',.5)
    slab('fl',-X,X,Y0,Y1,0,T('tile' if not dark else 'tile_dark',rough=.12,spec=.6),uv=6.0); slab('ce',-X,X,Y0,Y1,H,mat('cce','d8d4cc',.9))
    wm=mat('cw','d9c9a6' ,.8); lm=mat('cw2','3d6b8f',.6)
    for x in(-X,X): wall('w',(x,Y0),(x,Y1),2.4,H,wm); wall('w2',(x,Y0),(x,Y1),0,2.4,lm); rbox('t',.12,Y1-Y0,.2,mat('ctr','ffffff',.5),None,(x*.99,(Y0+Y1)/2,6.0),b=.02,c=.02,seg=1,n=2)
    wall('we',(-X,Y1),(X,Y1),0,H,mat('cwe','4a2028' if dark else 'd9c9a6',.8)); 
    for side in(-1,1):
        for y in(-26,-12.5,1.0): locker_row(side*(X-.45),y,6,-side)
        for i,y in enumerate((-15.0,-1.6)):
            rbox('dr',.14,3.2,7.0,mat('door','b5713a',.5),None,(side*(X-.04),y,3.5),b=.03,c=.03); rbox('drf',.2,3.7,7.3,mat('ctr','ffffff',.5),None,(side*(X+.02),y,3.6),b=.03,c=.03); quad('dn',2.0,.86,T(f'door{(i*2+(side>0))%3}'),None,(side*(X-.16),y,6.0),(0,0,-90*side)); rbox('dw',.05,1.0,1.6,mat('dglass','243040',.1),None,(side*(X-.12),y,4.6),b=.02,c=.02)
    for y in(-28,-20,-12,-4,4,12):
        rbox('lum',1.4,3.4,.16,mat('lumb','e8e8e8',.5),None,(0,y,H-.1),b=.03,c=.03)
        quad('lq',1.2,3.2,mat('lumof','6d7278',.4) if dark else mat('lumon','fff6e0',.5,emit=4),None,(0,y,H-.2),(-90,0,0))
        if not dark: area('l',(0,y,H-.3),(0,y,0),1.4,260,'fff1dc',3.2)
    # porta final
    if dark:
        rbox('xd',4.4,.24,8.0,mat('xdoor','2a0b0d',.35,spec=.6),None,(0,Y1-.12,4.0),b=.05,c=.05); rbox('xf',5.2,.18,8.5,mat('xfr','101012',.4),None,(0,Y1-.02,4.2),b=.05,c=.05)
        for sx in(-1,1):
            for z in(1.9,5.0): rbox('xp',1.6,.10,2.4,mat('xdoor2','44100f',.35),None,(sx*1.02,Y1-.27,z),b=.06,c=.06)
        quad('xq',2.2,.95,T('door3',emit=1.6),None,(0,Y1-.34,7.0)); ball('xk',.18,.18,.18,mat('gold','d8b25a',.25,metal=.9),None,(1.7,Y1-.45,3.6),n=12,k=6)
        quad('xs',4.2,.10,mat('xslit','ff2010',.5,emit=22),None,(0,Y1-.40,.08))
    for i,(x,y) in enumerate(((-1,-19.0),(1,-6.4),(-1,8.6))): frame(f'poster{i+1}',1.7,2.27,(x*(X-.08),y,4.6),(0,0,90*x),'ffffff',.07)
    cyl('bin',.55,1.5,mat('bin','4b5560',.5),None,(3.3,-9.0,.75),r2=.65,n=16); plant(-3.6,9.6,1.1)
def tree(x,y,s=1,seed=0):
    e=empty('tree',None,(x,y,0)); e.scale=(s,)*3; rr=random.Random(seed); rbox('tk',.9,.9,4.2,mat('trunk','7b4d2c',.8),e,(0,0,2.1),b=.05,c=.08)
    for i,(z,w) in enumerate(((5.0,4.6),(6.8,3.7),(8.3,2.4))): rbox('lv',w,w,2.0,mat(f'lvs{i}',['3f9444','4cab4e','63c25c'][i],.8),e,(rr.uniform(-.2,.2),rr.uniform(-.2,.2),z),(0,0,rr.uniform(-20,20)),b=.3,c=.45)
def bush(x,y,s=1): rbox('bu',2.6*s,1.5*s,1.5*s,mat('bush','4aa04c',.85),None,(x,y,.7*s),b=.3,c=.4)
def cloud(x,y,z,s=1):
    m=mat('cloud','ffffff',1,emit=.35)
    for dx,dz,w,h in((0,0,9,3),(-4,-.4,6,2.2),(4.2,-.3,6.5,2.3),(1,1.6,5,2.4)): rbox('cl',w*s,4*s,h*s,m,None,(x+dx*s,y,z+dz*s),b=.7*s,c=.9*s)
def exterior(night=False):
    if not night: world('cfe8ff',.95,'3f8fe8'); sun((48,8,28),4.6,'ffedcf',1.2)
    else: world('2c3268',1.0,'080a1c'); sun((42,-12,-28),1.1,'8aa0ff',2)
    slab('gr',-120,120,-90,120,0,T('grass',rough=.95),uv=10); slab('pa',-4.2,4.2,-80,19,.03,T('path',rough=.8),uv=5.0)
    for s in(-1,1): rbox('cb',.35,99,.25,mat('curb','d8d4ca',.8),None,(s*4.35,-30.5,.1),b=.05,c=.05)
    slab('st',-120,120,-62,-46,.05,mat('asph','474a52',.9)); 
    for x in range(-60,60,8): slab('ln',x,x+4,-54.3,-53.7,.07,mat('ln','f4e9c0',.8))
    br=T('brick',rough=.85,bump=.3); st=mat('stone','efe6d2',.7); rf=mat('roof','3a5a8c',.6); FY=22
    wins=[]
    def block(x0,x1,z1,y=FY,d=14):
        m=br; wall('bw',(x0,y),(x1,y),0,z1,br,uv=6); wall('bs',(x0,y+d),(x0,y),0,z1,br,uv=6); wall('bs2',(x1,y),(x1,y+d),0,z1,br,uv=6); slab('btp',x0,x1,y,y+d,z1,rf)
        rbox('cor',x1-x0+.8,.7,.8,st,None,((x0+x1)/2,y-.1,z1),b=.08,c=.08); rbox('bas',x1-x0+.4,.4,1.6,st,None,((x0+x1)/2,y-.05,.8),b=.05,c=.05); rbox('mid',x1-x0+.2,.3,.4,st,None,((x0+x1)/2,y-.05,8.2),b=.04,c=.04); rbox('sid',.7,d,.8,st,None,(x0,y+d/2,z1),b=.08,c=.08); rbox('sid',.7,d,.8,st,None,(x1,y+d/2,z1),b=.08,c=.08)
    block(-31,-8,16); block(8,31,16); block(-8,8,22,FY-3,17)
    def window(x,y,z,w=2.8,h=4.0):
        k=len(wins); gm=bpy.data.materials.new(f'win{k}'); gm.use_nodes=True; b=gm.node_tree.nodes['Principled BSDF']
        if night: b.inputs['Base Color'].default_value=(*lin('1a2030'),1); b.inputs['Emission Color'].default_value=(*lin('ffb04a'),1); b.inputs['Emission Strength'].default_value=3
        else: b.inputs['Base Color'].default_value=(*lin('7fb6e6'),1); b.inputs['Roughness'].default_value=.08; b.inputs['Metallic'].default_value=.35
        quad('wq',w,h,gm,None,(x,y-.12,z)); f=mat('wfrm','ffffff',.5); rbox('wt',w+.5,.3,.3,f,None,(x,y-.15,z+h/2),b=.04,c=.04); rbox('wb',w+.7,.55,.3,f,None,(x,y-.25,z-h/2),b=.04,c=.04)
        for sx in(-w/2,0,w/2): rbox('wv',.2 if sx else .13,.22,h,f,None,(x+sx,y-.14,z),b=.03,c=.03)
        rbox('wh',w,.2,.13,f,None,(x,y-.14,z+.3),b=.03,c=.03); wins.append((gm,x,z,y))
    for z in(4.4,12.0):
        for x in(-27.5,-22.5,-17.5,-12.5,12.5,17.5,22.5,27.5): window(x,FY,z)
    for x in(-5,5): window(x,FY-3,13.2,2.4,3.6)
    window(0,FY-3,13.2,3.2,3.6)
    # entrada
    y=FY-3
    e=empty('doorL',None,(-2.6,y-.15,0)); e2=empty('doorR',None,(2.6,y-.15,0))
    dm=mat('edoor','2b6cb8',.4); gl=mat('eglass','bfe4ff',.08,spec=.7) if not night else mat('eglass','ffb04a',.3,emit=2)
    for q,s in((e,1),(e2,-1)): rbox('ed',2.55,.2,6.4,dm,q,(s*1.3,0,3.9),b=.04,c=.04); rbox('eg',1.7,.24,2.6,gl,q,(s*1.3,0,4.9),b=.04,c=.04); rbox('eh',.12,.5,1.2,mat('gold','d8b25a',.25,metal=.9),q,(s*2.25,-.1,3.4),b=.03,c=.03)
    quad('dk',5.4,6.6,mat('dkin','0b0d14',1),None,(0,y-.05,4.0)); rbox('dff',6.2,.5,.6,st,None,(0,y-.2,7.4),b=.05,c=.05)
    for s in(-1,1): rbox('dfs',.5,.5,7.2,st,None,(s*3.0,y-.2,3.8),b=.05,c=.05); cyl('col',.55,8.2,st,None,(s*5.2,y-3.6,4.7),n=20); rbox('cbs',1.5,1.5,.6,st,None,(s*5.2,y-3.6,.9),b=.06,c=.06); rbox('cbt',1.5,1.5,.5,st,None,(s*5.2,y-3.6,8.9),b=.06,c=.06)
    rbox('por',13.4,5.2,1.0,st,None,(0,y-2.3,9.6),b=.08,c=.08)
    rbox('sgb',12.6,.4,2.75,mat('sgb','ffd23d',.5),None,(0,y-4.95,11.4),b=.06,c=.06); quad('sgn',12.2,2.5,T('sign',emit=.35 if not night else .12),None,(0,y-5.18,11.4))
    for i in range(3): rbox('stp',12.6-i*.9,4.6-i*1.2,.24,st,None,(0,y-2.6+i*.5,.12+i*.24),b=.04,c=.04)
    disc_clock((0,y-.1,18.6),1.75)
    # telhado da torre
    V=[(-8.6,y-.6,22),(8.6,y-.6,22),(8.6,y+17.6,22),(-8.6,y+17.6,22),(0,y+8.5,29)]; obj('rf',V,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],rf)
    for s in(-1,1):
        cyl('pole',.14,13,mat('metal','8d939c',.35,metal=.6),None,(s*9.4,10,6.5),n=10); rbox('fl',3.4,.08,2.0,mat('flg','2fa866' if s<0 else '2b6cb8',.7),None,(s*9.4+1.8,10,11.8),b=.02,c=.02); ball('pb',.25,.25,.25,mat('gold','d8b25a',.25,metal=.9),None,(s*9.4,10,13.1),n=10,k=6)
        for yy in(12,6,0,-6,-12,-18): bush(s*6.4,yy,.95)
        for i,yy in enumerate((8,-6,-20,-34)): tree(s*(13+i%2*2),yy,1.0+.12*(i%3),i+10*(s>0))
        for yy in(3,-15,-31):
            cyl('lp',.12,6.4,mat('lpm','2b2f38',.4),None,(s*5.4,yy,3.2),n=10); rbox('lpl',.7,.7,.8,mat('lpl','fff0c0',.4,emit=1.0 if not night else 9),None,(s*5.4,yy,6.7),b=.08,c=.1); rbox('lpt',.95,.95,.16,mat('lpm','2b2f38',.4),None,(s*5.4,yy,7.2),b=.03,c=.05)
            if night: point('lpp',(s*5.4,yy,6.1),160,'ffc070',.4)
        rbox('bn',3.4,.9,.16,mat('bench','a8683a',.6),None,(s*8.2,-10,1.2),(0,0,90),b=.03,c=.03); rbox('bn2',3.4,.14,.9,mat('bench','a8683a',.6),None,(s*8.75,-10,1.95),(0,0,90),b=.03,c=.03)
        for i in range(14): rbox('fc',.5,.14,1.9,mat('fence','ffffff',.6),None,(s*(12+i*1.6),-42,.95),b=.06,c=.05,seg=1,n=2)
        rbox('fcr',24,.10,.22,mat('fence','ffffff',.6),None,(s*22.5,-41.9,1.3),b=.02,c=.02)
    # onibus escolar
    b=empty('bus',None,(-13,-29,0)); b.rotation_euler=(0,0,R(12)); yl=mat('bus','f7b417',.3,spec=.6)
    rbox('bb',4.2,12,4.6,yl,b,(0,0,3.3),b=.3,c=.4); rbox('bh',3.8,2.6,2.4,yl,b,(0,-6.6,2.2),b=.25,c=.35); rbox('bs',4.26,11.4,.25,mat('busb','1a1a1e',.4),b,(0,0,2.5),b=.03,c=.05)
    for i in range(5):
        for s in(-1,1): rbox('bw',.06,1.6,1.4,mat('busw','243a52',.08,spec=.8),b,(s*2.1,-4.4+i*2.15,4.2),b=.02,c=.05)
    quad('bwf',3.4,1.6,mat('busw','243a52',.08,spec=.8),b,(0,-6.03,4.3))
    for s in(-1,1):
        for yy in(-5.4,3.6): cyl('wh',.95,.6,mat('tire','18181b',.7),b,(s*1.95,yy,.95),(0,90,0),n=20); cyl('whc',.45,.64,mat('hub','c8ccd4',.3,metal=.6),b,(s*1.95,yy,.95),(0,90,0),n=12)
    # casas ao fundo (estilo cidade Roblox)
    for i,(x,yy,w,h,co) in enumerate(((-52,30,16,12,'f29f7a'),(-46,2,13,10,'8fd0c8'),(50,28,16,13,'f2d06a'),(47,0,13,10,'b79af0'),(-62,-24,16,14,'f28ca0'),(60,-24,16,12,'8fc0f2'),(-30,60,18,26,'c9b8a4'),(28,62,18,30,'a8b8cc'),(0,75,20,34,'d0c0b0'))):
        rbox('hs',w,12,h,mat('hs'+co,co,.8),None,(x,yy,h/2),b=.1,c=.1); obj('hr',[(x-w/2-.6,yy-6.6,h),(x+w/2+.6,yy-6.6,h),(x+w/2+.6,yy+6.6,h),(x-w/2-.6,yy+6.6,h),(x-w/2-.6,yy,h+4),(x+w/2+.6,yy,h+4)],[(0,1,5,4),(2,3,4,5),(1,2,5),(3,0,4)],mat('hr%d'%(i%3),['a8443a','4a5a78','6a4a3a'][i%3],.8))
        for k in(-1,1):
            for z in range(3,int(h)-1,5): quad('hw',2.2,2.4,mat('hwin','bfe0ff',.1,emit=0 if not night else 0) if not night else mat('hwinn','ffd48a',.4,emit=2.0 if (i+k+z)%3 else .05),None,(x+k*w*.25,yy-6.08,z+.6))
    if not night:
        for i,(x,yy,z,s) in enumerate(((-34,70,44,1.5),(26,85,50,1.8),(-6,95,60,1.5),(48,60,38,1.2),(-60,50,36,1.3))): cloud(x,yy,z,s)
    else:
        rr=random.Random(4); sm=mat('star','ffffff',1,emit=6)
        for i in range(90): ball('sr',.22,.22,.22,sm,None,(rr.uniform(-90,90),rr.uniform(80,100),rr.uniform(26,110)),n=5,k=3)
        ball('moon',6,6,6,mat('moon','fff1c8',1,emit=1.15),None,(20,95,62),n=28,k=14)
    return dict(doorL=e,doorR=e2,wins=wins)
