"""Rostos 2D vetoriais desenhados por quadro (decal), estilo Roblox."""
import skia, math
S=1024
def C(h,a=255): h=h.lstrip('#'); return skia.Color(int(h[0:2],16),int(h[2:4],16),int(h[4:6],16),a)
def P(c,w=None,a=255,cap=True):
    p=skia.Paint(AntiAlias=True,Color=C(c,a))
    if w: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap)
    return p
def path(*a):
    b=skia.Path(); 
    for op in a:
        k=op[0]
        if k=='M': b.moveTo(*op[1:])
        elif k=='L': b.lineTo(*op[1:])
        elif k=='Q': b.quadTo(*op[1:])
        elif k=='C': b.cubicTo(*op[1:])
        elif k=='Z': b.close()
    return b
DEF=dict(open=1.0,openL=None,openR=None,px=0.0,py=0.0,ps=1.0,brow=0.0,browL=None,browR=None,ang=0.0,
         smirk=1.0,mo=0.0,mw=1.0,mr=0.0,curve=0.0,grit=0.0,sweat=0.0,blush=0.0,shade=0.0,red=0.0,tear=0.0,puff=0.0,grin=0.0,sy=0.0)
def mouth(c,cx,cy,hw,p,col='111111',lw=13,teeth=True,buck=False,skew=0):
    o=p['mo']; w=hw*p['mw']*(1-0.5*p['mr']); cu=p['curve']*55
    if p['grit']>.05:
        g=p['grit']; h=70*g
        r=skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(cx-w,cy-h,cx+w,cy+h),h*.7,h*.7)
        c.drawRRect(r,P('f7f7f2')); c.save(); c.clipRRect(r,True)
        c.drawLine(cx-w,cy,cx+w,cy,P(col,8))
        n=8
        for i in range(1,n): x=cx-w+2*w*i/n; c.drawLine(x,cy-h,x,cy+h,P(col,6))
        c.restore(); c.drawRRect(r,P(col,lw)); return
    if o<.04:
        c.drawPath(path(('M',cx-w,cy-cu*.6+skew),('Q',cx,cy+cu*1.4,cx+w,cy-cu*.6-skew)),P(col,lw)); 
        if buck and p['curve']>.2:
            for s in(-1,1): c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx+(-34 if s<0 else 2),cy+cu*.35,32,44),6,6),P('ffffff')); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx+(-34 if s<0 else 2),cy+cu*.35,32,44),6,6),P(col,7))
        return
    H=o*230; up=-H*(.25+.25*p['mr'])
    pt=path(('M',cx-w,cy-cu+skew),('C',cx-w*.7,cy+up-cu*.2,cx+w*.7,cy+up-cu*.2,cx+w,cy-cu-skew),('C',cx+w*1.02,cy+H*.95,cx-w*1.02,cy+H*.95,cx-w,cy-cu+skew),('Z',))
    if p['mr']>.6:
        pt=skia.Path(); pt.addOval(skia.Rect.MakeLTRB(cx-w,cy-H*.45,cx+w,cy+H*.75))
    c.drawPath(pt,P('4a0d14')); c.save(); c.clipPath(pt,True)
    b=pt.getBounds()
    c.drawOval(skia.Rect.MakeLTRB(cx-w*.62,b.bottom()-H*.36,cx+w*.62,b.bottom()+H*.3),P('e0606a'))
    if teeth: c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(cx-w*1.1,b.top()-20,cx+w*1.1,b.top()+min(52,H*.3)),10,10),P('ffffff'))
    c.restore(); c.drawPath(pt,P(col,lw))
def sweat(c,x,y,s,a):
    pt=path(('M',x,y-46*s),('C',x+34*s,y+4*s,x+26*s,y+38*s,x,y+38*s),('C',x-26*s,y+38*s,x-34*s,y+4*s,x,y-46*s),('Z',))
    c.drawPath(pt,P('7fd0ff',a=int(235*a))); c.drawPath(pt,P('2b7fc4',5,a=int(255*a))); c.drawCircle(x-8*s,y+14*s,7*s,P('ffffff',a=int(230*a)))
# ------------------------------------------------------------ DECORAR (rosto "Man" da referencia)
def eye_man(c,x0,x1,yt,yb,xi0,xi1,op,ix,iy,ir,p,flip):
    # x0 canto externo, x1 canto interno
    h=(yb-yt); cy=yb-h*.42
    if op<.12:
        c.drawPath(path(('M',x0,yb-8),('Q',(x0+x1)/2,yb+14,x1,yb-8)),P('0c0c0c',15)); return
    ex=max(0,op-1); top=yb-h*min(op,1)-ex*72; bot=yb+ex*46
    if ex<.25:
        pt=path(('M',x0,yb-18),('L',xi0,top+4),('L',xi1,top),('L',x1,yb-2),('Q',(x0+x1)/2,bot+4,x0,yb-18),('Z',))
    else:
        k=.5522; mx=(x0+x1)/2; my=(top+bot)/2; rx=abs(x1-x0)/2*(1+.06*ex); ry=(bot-top)/2
        pt=skia.Path(); pt.addOval(skia.Rect.MakeLTRB(mx-rx,my-ry,mx+rx,my+ry))
    c.drawPath(pt,P('ffffff')); c.save(); c.clipPath(pt,True)
    r=ir*p['ps']; yy=(iy if ex<.25 else (top+bot)/2)+p['py']*34; xx=ix+p['px']*52
    if ex>=.25: xx=(x0+x1)/2+p['px']*52
    c.drawCircle(xx,yy,r,P('0b0b0b')); c.drawCircle(xx+r*.32,yy-r*.3,r*.27,P('8d8d8d' if ex<.25 else 'ffffff'))
    c.restore(); c.drawPath(pt,P('0c0c0c',11 if ex<.25 else 13))
    if ex<.25: c.drawPath(path(('M',x0,yb-16),('L',xi0,top+3),('L',xi1,top)),P('0c0c0c',17))
def decorar(c,p):
    b=p['brow']; bl=p['browL'] if p['browL'] is not None else b; br=p['browR'] if p['browR'] is not None else b
    ol=p['openL'] if p['openL'] is not None else p['open']; orr=p['openR'] if p['openR'] is not None else p['open']
    # sobrancelhas
    for s,bb in((-1,bl),(1,br)):
        c.save(); mx=275 if s<0 else 790; my=300
        c.translate(mx,my-bb*58-max(0,(ol if s<0 else orr)-1)*42); c.rotate(-s*p['ang']*20)
        c.translate(-mx,-my)
        if s<0:
            c.drawPath(path(('M',118,346),('C',150,300,190,268,256,262),('L',440,276),('L',432,306),('L',250,300),('C',205,300,165,322,134,356),('Z',)),P('0c0c0c'))
            c.drawPath(path(('M',122,322),('Q',146,292,176,280)),P('0c0c0c',7))
        else:
            c.drawPath(path(('M',640,300),('L',636,272),('C',720,262,770,248,812,258),('C',850,280,868,302,884,336),('L',866,344),('C',846,318,826,298,790,290),('C',750,284,700,298,640,300),('Z',)),P('0c0c0c'))
            c.drawPath(path(('M',818,244),('Q',856,262,874,298)),P('0c0c0c',7))
        c.restore()
    eye_man(c,166,384,373,444,200,344,ol,279,404,43,p,False)
    eye_man(c,842,618,364,432,802,656,orr,726,392,43,p,True)
    e=max(ol,orr)
    if e<1.2:
        c.drawPath(path(('M',232,342),('L',384,336)),P('0c0c0c',5)); c.drawPath(path(('M',616,330),('L',772,328)),P('0c0c0c',5))
        c.drawPath(path(('M',398,350),('Q',440,388,404,424)),P('0c0c0c',9)); c.drawPath(path(('M',604,346),('Q',570,380,592,418)),P('0c0c0c',9))
    sm=p['smirk']*(1 if p['mo']<.04 and p['grit']<.05 else 0)
    if sm>.5:
        c.drawPath(path(('M',290,776),('L',470,764),('C',600,762,690,744,748,676)),P('0c0c0c',14)); c.drawPath(path(('M',290,750),('Q',286,780,300,806)),P('0c0c0c',9))
    else:
        mouth(c,515,752,150,p,skew=8*p['smirk'],lw=14)
    if p['smirk']>.5: c.drawPath(path(('M',858,577),('C',832,640,806,690,786,816)),P('0c0c0c',7))
    if p['blush']>0:
        for x in(200,826): c.drawOval(skia.Rect.MakeXYWH(x-70,560,140,70),P('ff7d7d',a=int(110*p['blush'])))
    if p['sweat']>0: sweat(c,925,470+p['sy']*180,1.25,p['sweat']); sweat(c,95,560+p['sy']*180,1.0,p['sweat'])
# ------------------------------------------------------------ AMIGO
def amigo(c,p):
    ol=p['openL'] if p['openL'] is not None else p['open']; orr=p['openR'] if p['openR'] is not None else p['open']
    bl=p['browL'] if p['browL'] is not None else p['brow']; br=p['browR'] if p['browR'] is not None else p['brow']
    for s,op,bb in((-1,ol,bl),(1,orr,br)):
        mx=512+s*205; my=410
        if op<.15:
            c.drawPath(path(('M',mx-92,my+16),('Q',mx,my-46 if p['curve']>.6 else my+52,mx+92,my+16)),P('1c120c',20))
        else:
            rx=92*(1+.06*max(0,op-1)); ry=108*min(op,1.55)
            r=skia.Rect.MakeLTRB(mx-rx,my-ry,mx+rx,my+ry); c.drawOval(r,P('ffffff')); c.save(); q=skia.Path(); q.addOval(r); c.clipPath(q,True)
            x=mx+p['px']*44-s*12; y=my+p['py']*48; k=p['ps']
            c.drawCircle(x,y,58*k,P('5a3517')); c.drawCircle(x,y,36*k,P('0c0705')); c.drawCircle(x+20*k,y-22*k,17*k,P('ffffff'))
            c.restore(); c.drawOval(r,P('1c120c',15))
        c.save(); c.translate(mx,my-150-bb*52-max(0,op-1)*56); c.rotate(-s*p['ang']*-22 if False else -s*(p['ang']*22)); c.drawPath(path(('M',-92,16),('Q',0,-34,92,10)),P('2a170c',34)); c.restore()
    for s in(-1,1):
        for dx,dy in((0,0),(34,22),(-30,24)): c.drawCircle(512+s*330+dx,610+dy,9,P('9c5a30'))
        if p['blush']>0: c.drawOval(skia.Rect.MakeXYWH(512+s*330-85,575,170,90),P('ff6b5a',a=int(120*p['blush'])))
    mouth(c,512,748,170,p,col='1c120c',lw=15,buck=True)
    if p['sweat']>0: sweat(c,915,330+p['sy']*180,1.3,p['sweat']); sweat(c,110,430+p['sy']*180,1.1,p['sweat'])
    if p['red']>0: c.drawCircle(512,585,52,P('ff4a3a',a=int(200*p['red'])))
# ------------------------------------------------------------ PROFESSOR
def professor(c,p):
    if p['shade']>0:
        sh=skia.GradientShader.MakeLinear([skia.Point(0,60),skia.Point(0,640)],[C('08060c',int(225*p['shade'])),C('08060c',0)]); q=skia.Paint(AntiAlias=True); q.setShader(sh); c.drawRect(skia.Rect.MakeWH(S,S),q)
    ol=p['open']; 
    for s in(-1,1):
        mx=512+s*200; my=400
        rx=88; ry=74*min(ol,1.7) if ol>1 else 74*ol
        if ol<.12: c.drawPath(path(('M',mx-86,my),('Q',mx,my+34,mx+86,my)),P('120d0b',16))
        else:
            r=skia.Rect.MakeLTRB(mx-rx,my-ry,mx+rx,my+ry); q=skia.Path(); q.addOval(r)
            c.drawPath(q,P('ffffff' if p['red']<.5 else 'fff3df')); c.save(); c.clipPath(q,True)
            x=mx+p['px']*46; y=my+p['py']*36; k=p['ps']
            if p['red']>.3:
                c.drawCircle(x,y,60*k,P('ff2a12')); c.drawCircle(x,y,40*k,P('ffb02a')); c.drawCircle(x,y,20*k,P('1a0000'))
            else: c.drawCircle(x,y,46*k,P('2b2b33')); c.drawCircle(x,y,26*k,P('050506')); c.drawCircle(x+15*k,y-15*k,11*k,P('ffffff'))
            if ol<=1.05: c.drawRect(skia.Rect.MakeLTRB(mx-rx,my-ry-5,mx+rx,my-ry*.30),P('c9a68c'))   # palpebra pesada
            c.restore(); c.drawPath(q,P('120d0b',13))
            if ol<=1.05: c.drawLine(mx-rx+6,my-ry*.30,mx+rx-6,my-ry*.30,P('120d0b',14))
        c.drawPath(path(('M',mx-70,my+ry+34),('Q',mx,my+ry+58,mx+70,my+ry+34)),P('6d5144',7,a=170))
        c.save(); c.translate(mx,my-132-p['brow']*50); c.rotate(-s*(-10+p['ang']*22) if True else 0); c.drawPath(path(('M',-96,14),('L',-88,-20),('Q',0,-34,96,-14),('L',92,12),('Q',0,-2,-96,14),('Z',)),P('3a3a40')); c.restore()
    g=p['grin']
    if g>.02:
        w=170+215*g; cy=720; cu=95*g; H=40+112*g
        pt=path(('M',512-w,cy-cu*1.25),('Q',512,cy+cu*.55,512+w,cy-cu*1.25),('Q',512,cy+cu*.55+H*2.0,512-w,cy-cu*1.25),('Z',))
        c.drawPath(pt,P('1a0406')); c.save(); c.clipPath(pt,True); c.drawPath(pt,P('f4efdc'))
        n=15
        for i in range(1,n):
            x=512-w+2*w*i/n; c.drawLine(x,cy-260,x,cy+320,P('2a1512',8))
        c.drawPath(path(('M',512-w,cy-cu*1.25),('Q',512,cy+cu*.55+H,512+w,cy-cu*1.25)),P('2a1512',10))
        c.restore(); c.drawPath(pt,P('120608',16))
        for s in(-1,1): c.drawPath(path(('M',512+s*(w+4),cy-cu*1.25-44),('Q',512+s*(w+44),cy-cu*1.25,512+s*(w+6),cy-cu*1.25+46)),P('120608',11))
    else:
        c.drawPath(path(('M',512-190,640),('Q',512-250,700,512-215,780)),P('6d5144',8,a=190)); c.drawPath(path(('M',512+190,640),('Q',512+250,700,512+215,780)),P('6d5144',8,a=190))
        mouth(c,512,740,135,p,col='241512',lw=14)
# ------------------------------------------------------------ ALUNOS
def aluno(c,p,style=0):
    for s in(-1,1):
        mx=512+s*(175+8*style%20); my=430
        if p['open']<.15: c.drawPath(path(('M',mx-60,my),('Q',mx,my+34,mx+60,my)),P('141010',16)); continue
        if style%2==0:
            r=skia.Rect.MakeLTRB(mx-46,my-78*p['open'],mx+46,my+78*p['open']); c.drawOval(r,P('0d0d10')); c.drawCircle(mx+16+p['px']*14,my-32,17,P('ffffff')); c.drawCircle(mx-12+p['px']*14,my+30,8,P('ffffff',a=180))
        else:
            r=skia.Rect.MakeLTRB(mx-74,my-82*p['open'],mx+74,my+82*p['open']); c.drawOval(r,P('ffffff')); c.save(); q=skia.Path(); q.addOval(r); c.clipPath(q,True)
            c.drawCircle(mx+p['px']*34,my+p['py']*30,40*p['ps'],P('17324f')); c.drawCircle(mx+p['px']*34+13,my-14,12*p['ps'],P('ffffff')); c.restore(); c.drawOval(r,P('0d0d10',12))
        if style in(2,3,6): 
            for k in(0,1): c.drawLine(mx+s*(60+k*8),my-46+k*34,mx+s*(104+k*4),my-70+k*34,P('0d0d10',10))
        c.save(); c.translate(mx,my-140-p['brow']*40); c.rotate(-s*p['ang']*18); c.drawPath(path(('M',-60,8),('Q',0,-20,60,8)),P('1b1210',18)); c.restore()
    mouth(c,512,700,130,p,col='141010',lw=14)
FN=dict(dec=decorar,ami=amigo,prof=professor)
def draw(char,params,out,size=768):
    p=dict(DEF); st=0
    if char.startswith('al'): st=int(char[2:] or 0)
    p.update(params or {})
    s=skia.Surface(size,size); c=s.getCanvas(); c.clear(0); c.scale(size/S,size/S)
    if char.startswith('al'): aluno(c,p,st)
    else: FN[char](c,p)
    s.makeImageSnapshot().save(out,skia.kPNG)
if __name__=='__main__':
    import os
    T=[('dec',{}),('dec',dict(open=2,ps=.45,smirk=0,mo=.9,mr=.3,brow=.8,sweat=1)),('dec',dict(open=1.5,ps=.6,smirk=0,grit=1,ang=.6,sweat=1,px=-.6)),('dec',dict(mo=.5,mw=.8,smirk=1)),
       ('ami',dict(curve=1)),('ami',dict(mo=.9,curve=.8,open=0)),('ami',dict(open=.5,brow=.5,mo=.5,mr=.8,red=1)),('ami',dict(open=1.5,ps=.5,curve=-.8,sweat=1,brow=1)),
       ('prof',{}),('prof',dict(ang=.6,mo=.6)),('prof',dict(open=1.5,ps=.5,grin=1,red=1,shade=.6,brow=.3)),('al1',dict(curve=.5)),('al0',dict(curve=.6)),('al2',dict(px=1)),('al3',dict(px=-1,curve=-.4)),('dec',dict(open=0))]
    W=384; sh=skia.Surface(W*4,W*4); c=sh.getCanvas(); c.clear(skia.Color(205,190,180))
    for i,(a,b) in enumerate(T):
        draw(a,b,'tex/_t.png'); im=skia.Image.open('tex/_t.png'); c.drawImageRect(im,skia.Rect.MakeXYWH(i%4*W,i//4*W,W,W),skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear))
    sh.makeImageSnapshot().save('tex/_sheet.png',skia.kPNG); os.remove('tex/_t.png')
