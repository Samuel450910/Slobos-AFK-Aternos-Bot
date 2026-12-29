import skia, numpy as np, cv2, random, math
from faces import C,P,path,draw
IMG='/root/.claude/uploads/7dc354fd-1cb8-5cb4-b87c-faaab3795c81/59854c15-image.jpg'
F=lambda sz,w=skia.FontStyle.kBlack_Weight,fam='Inter': skia.Font(skia.FontMgr().matchFamilyStyle(fam,skia.FontStyle(w,5,skia.FontStyle.kUpright_Slant)),sz)
def surf(w,h,bg=None):
    s=skia.Surface(w,h); c=s.getCanvas(); c.clear(C(bg) if bg else 0); return s,c
def save(s,n): s.makeImageSnapshot().save('tex/'+n,skia.kPNG)
def arr(s): return s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3].astype(np.float32)
def wr(n,a): cv2.imwrite('tex/'+n,cv2.cvtColor(np.clip(a,0,255).astype(np.uint8),cv2.COLOR_RGB2BGR))
rng=np.random.default_rng(3)
def noise(h,w,s):
    n=rng.random((max(2,h//s+2),max(2,w//s+2))).astype(np.float32); return cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC)
def text(c,t,x,y,f,p,center=True):
    w=f.measureText(t); c.drawString(t,x-(w/2 if center else 0),y,f,p); return w
def fit(t,maxw,sz,w=skia.FontStyle.kBlack_Weight):
    f=F(sz,w); m=f.measureText(t); return F(sz*min(1,maxw/m),w)
# ---- torso frente: 1px img = 4.6 tex
def torso():
    N=1200; x0,x1,y0,y1=230,487,557,836
    sx=N/(x1-x0); sy=N/(y1-y0); X=lambda x:(x-x0)*sx; Y=lambda y:(y-y0)*sy
    s,c=surf(N,N,'0b0b0c')
    g=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,Y(640))],[C('2f2f33'),C('0e0e0f')]); q=skia.Paint(); q.setShader(g); c.drawRect(skia.Rect.MakeWH(N,Y(640)),q)
    for a,b in((284,313),(401,436)):
        g=skia.GradientShader.MakeLinear([skia.Point(X(a),0),skia.Point(X(b),0)],[C('050505'),C('1a1a1c')] if a<300 else [C('1a1a1c'),C('050505')]); q=skia.Paint(); q.setShader(g); q.setAlphaf(.75); c.drawRect(skia.Rect.MakeLTRB(X(a),0,X(b),N),q)
    # camisa azul
    L,R=X(312.5),X(401.5)
    g=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(0,N)],[C('1c72bd'),C('1470c4'),C('0a58a6'),C('0b5cae'),C('0f66ba')],[0,.2,.45,.75,1]); q=skia.Paint(); q.setShader(g); c.drawRect(skia.Rect.MakeLTRB(L,0,R,N),q)
    for e,d in((L,1),(R,-1)):
        g=skia.GradientShader.MakeLinear([skia.Point(e,0),skia.Point(e+d*40,0)],[C('000000',120),C('000000',0)]); q=skia.Paint(); q.setShader(g); c.drawRect(skia.Rect.MakeLTRB(min(e,e+d*40),0,max(e,e+d*40),N),q)
    # gola + pescoco
    cx=X(357)
    c.save(); c.clipRect(skia.Rect.MakeLTRB(L,0,R,N)); c.drawOval(skia.Rect.MakeLTRB(cx-X(230+50),-Y(557+33),cx+X(230+50),Y(557+33)),P('1a5fa3')); c.restore()
    c.drawOval(skia.Rect.MakeLTRB(cx-X(230+42),-Y(557+23),cx+X(230+42),Y(557+23)),P('e9e9ea'))
    a=arr(s)
    # moto: silhueta redesenhada em vetor sobre a base suave da referencia
    im=cv2.cvtColor(cv2.imread(IMG),cv2.COLOR_BGR2RGB)[612:738,310:405].astype(np.float32)
    up=cv2.GaussianBlur(cv2.resize(im[...,2],None,fx=sx,fy=sy,interpolation=cv2.INTER_CUBIC),(0,0),3.0)
    soft=np.zeros((N,N),np.float32); m=np.clip((118-up)/80,0,1)**1.3; ox,oy=int(X(310)),int(Y(612)); h,w=m.shape
    h=min(h,N-oy); w=min(w,N-ox); soft[oy:oy+h,ox:ox+w]=m[:h,:w]
    ed=np.clip(np.minimum(np.arange(N)-oy-10,oy+h-14-np.arange(N))/30,0,1); soft*=ed[:,None]
    s3,c3=surf(N,N); c3.save(); c3.clipRect(skia.Rect.MakeLTRB(L,0,R,N)); c3.scale(sx/10,sy/10); c3.translate(720,30)   # coords do recorte moto.png (10x)
    k='05070c'
    c3.drawPath(path(('M',60,742),('L',180,735),('Q',290,745,345,850),('L',450,862),('Q',520,800,640,790),('Q',735,740,765,655),('L',785,585),('L',812,640),('Q',800,710,772,735),('L',772,900),('L',700,985),('Q',680,1110,560,1230),('L',300,1260),('L',60,1230),('Z',)),P(k))
    c3.drawLine(425,706,530,712,P(k,48)); c3.drawLine(530,716,740,722,P(k,20)); c3.drawCircle(832,782,36,P(k)); c3.drawLine(770,905,880,905,P(k,26))
    c3.drawLine(770,930,905,1230,P(k,34)); c3.drawLine(850,935,960,1220,P(k,30)); c3.drawPath(path(('M',800,1130),('Q',900,1040,1010,1085),('L',1010,1170),('Q',900,1130,810,1200),('Z',)),P(k))
    c3.drawOval(skia.Rect.MakeLTRB(750,1130,1060,1700),P(k,56)); [c3.drawLine(905,1415,905+math.sin(q)*140,1415-math.cos(q)*270,P(k,8)) for q in np.linspace(0,6.283,13)[:-1]]
    c3.drawPath(path(('M',110,1270),('Q',190,1420,300,1400),('L',470,1360),('L',620,1365),('Q',680,1280,690,1130)),P(k,46)); c3.drawLine(425,1370,408,1500,P(k,26)); c3.drawLine(535,1390,525,1465,P(k,40))
    c3.drawOval(skia.Rect.MakeLTRB(-60,930,330,1420),P(k,40))
    c3.drawPath(path(('M',610,960),('Q',670,980,650,1060),('Q',620,1040,610,960),('Z',)),P('0f5fae')); c3.drawPath(path(('M',200,1270),('Q',300,1240,400,1290),('Q',300,1330,215,1310),('Z',)),P('0c3f78'))
    c3.restore(); vv=s3.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32); al=vv[...,3:]/255
    xs=np.arange(N); inn=((xs>L)&(xs<R)).astype(np.float32)[None,:,None]
    a=a*(1-soft[...,None]*inn*.85)+np.array([4,6,12])*soft[...,None]*inn*.85
    a=a*(1-al)+vv[...,:3]*al
    # barra
    yy=int(Y(787)); a[yy:yy+int(6*sy)]=a[yy:yy+int(6*sy)]*.75+np.array([52,56,62])*.62
    a[yy-10:yy]*=.6
    a+= (noise(N,N,3)[...,None]-.5)*5
    wr('dec_torso.png',a)
    s,c=surf(512,512,'0d0d0e'); a=arr(s)+(noise(512,512,3)[...,None]-.5)*8+(noise(512,512,60)[...,None]-.5)*10; a[int(512*.2):int(512*.225)]+=22; wr('dec_jacket.png',a)
def jeans():
    H,W=1024,1024
    a=np.zeros((H,W,3),np.float32)+np.array([13,18,17])
    n=rng.random((H//4,W//4)).astype(np.float32)
    k=np.zeros((5,5),np.float32); 
    for i in range(5): k[4-i,i]=1/5
    n=cv2.filter2D(n,-1,k,borderType=cv2.BORDER_REFLECT); n=(n-n.mean())/n.std(); n=cv2.resize(n,(W,H),interpolation=cv2.INTER_CUBIC)
    v=np.clip(n-.2,0,3)[...,None]*np.array([13,25,19])
    big=np.clip(noise(H,W,150)*1.1,0,1.2)[...,None]; a+=v*(.75+big)*1.25
    a[:,:]*=1.05
    y=int(H*.545); a[y-26:y]*=.35; a[y:y+30]=a[y:y+30]*.6+np.array([44,48,50])*.6     # dobra no joelho
    ys=int(H*.735)
    for x in range(0,W,34): cv2.line(a,(x,ys),(x+20,ys),(52,66,58),3)
    a[int(H*.80):]=a[int(H*.80):]*.12+2
    wr('dec_jeans.png',a)
    for nme,base,st in(('jeans_blue.png',(38,66,122),(140,120,70)),('pants_prof.png',(46,42,46),None),('pants_st.png',(44,50,74),None)):
        a=np.zeros((512,512,3),np.float32)+np.array(base); nn=cv2.resize(n,(512,512)); a+=nn[...,None]*(7 if st else 2.5)
        if st:
            for x in range(0,512,18): cv2.line(a,(x,470),(x+10,470),st,2)
            a[485:]*=.75
        wr(nme,a)
def hair(name,cols):
    H,W=256,512; u=np.linspace(0,1,W); a=np.zeros((H,W,3),np.float32)
    keys=np.array([0,.07,.2,.3,.42,.55,.64,.78,.9,1.0]); idx=[0,1,3,1,2,1,3,2,1,0]; cs=np.array(cols,np.float32)[idx]
    for ch in range(3): a[:,:,ch]=np.interp(u,keys,cs[:,ch])
    # fluxo ao longo do fio
    sh=(noise(H,W,64)-.5)*46; xx=(np.arange(W)[None]+sh).astype(np.float32); yy=np.repeat(np.arange(H)[:,None],W,1).astype(np.float32); a=cv2.remap(a,xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    v=np.linspace(0,1,H)[:,None,None]; a*=(.78+.42*np.sin(np.pi*np.clip(v*1.05,0,1))**1.0); a*=1-.35*np.clip((v-.9)/.1,0,1)
    fine=cv2.resize(rng.random((1,W//3)).astype(np.float32),(W,H))[...,None]; a*=(.9+.2*fine)
    wr(name,a)
def placa(name,l1,lines,col):
    W,H=1400,900; s,c=surf(W,H,'5a3517')
    a=arr(s); grain=cv2.resize(rng.random((H//3,6)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); a*=(.82+.36*grain[...,None]); 
    s2=skia.Surface(W,H); c=s2.getCanvas(); c.drawImage(skia.Image.fromarray(np.dstack([np.clip(a,0,255).astype(np.uint8),np.full((H,W),255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType),0,0)
    r=skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(48,48,W-48,H-48),40,40); c.drawRRect(r,P('fffaf0')); c.drawRRect(r,P(col,16))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(48,48,W-48,285),40,40),P(col)); c.drawRect(skia.Rect.MakeLTRB(48,200,W-48,285),P(col))
    text(c,l1,W/2,225,fit(l1,W-200,170),P('ffffff'))
    n=len(lines); fs=min(fit(l,W-190,215 if n<3 else 150).getSize() for l in lines); y=(285+H-48)/2-(n-1)*fs*.56+fs*.36
    for l in lines: text(c,l,W/2,y,F(fs),P('17171c')); y+=fs*1.12
    save(s2,name)
def board(name,lines,extra=True,col='173f33'):
    W,H=1600,820; s,c=surf(W,H,col); a=arr(s); a+=(noise(H,W,120)[...,None]-.5)*34+(noise(H,W,9)[...,None]-.5)*8
    s2=skia.Surface(W,H); c=s2.getCanvas(); c.drawImage(skia.Image.fromarray(np.dstack([np.clip(a,0,255).astype(np.uint8),np.full((H,W),255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType),0,0)
    ch=P('f3f3ea',a=235)
    for (t,x,y,sz,cc) in lines: text(c,t,x,y,fit(t,W-160,sz),P(cc,a=240))
    if extra:
        for i in range(5): c.drawCircle(150+i*46,690,16,P('f0d060',6,a=190))
        c.drawPath(path(('M',1290,640),('L',1430,640),('L',1360,520),('Z',)),P('9fd8ff',7,a=210)); c.drawRect(skia.Rect.MakeXYWH(1460,550,90,90),P('ffb0a0',7,a=210))
    a=arr(s2); er=noise(H,W,3)[...,None]; a2=a*(.86+.14*er); wr(name,a2)
def misc():
    # tijolo
    W=1024; a=np.zeros((W,W,3),np.float32)+np.array([196,178,160]); bh,bw=64,170
    for j in range(16):
        for i in range(-1,7):
            x=i*bw+(j%2)*bw//2; y=j*bh; v=rng.uniform(.86,1.1); col=np.array([176,82,58])*v; cv2.rectangle(a,(x+5,y+5),(x+bw-6,y+bh-6),col.tolist(),-1)
    a+=(noise(W,W,4)[...,None]-.5)*16; wr('brick.png',a)
    # piso madeira
    a=np.zeros((W,W,3),np.float32)
    for i in range(8):
        off=int(rng.integers(0,W)); 
        for k in range(2):
            v=rng.uniform(.84,1.08); g=cv2.resize(rng.random((W//2//40+2,24)).astype(np.float32),(W//8,W//2),interpolation=cv2.INTER_CUBIC) ; g=cv2.GaussianBlur(g,(0,0),1.2)
            pl=np.array([190,128,74])*v*(.86+.26*g[...,None]); pl[:, :3]*=.55; pl[:3]*=.55
            a[k*W//2:(k+1)*W//2,i*W//8:(i+1)*W//8]=pl
        a[:,i*W//8:(i+1)*W//8]=np.roll(a[:,i*W//8:(i+1)*W//8],off,0)
    wr('wood.png',a)
    # ladrilho
    for n,c1,c2 in(('tile.png',(226,226,220),(168,190,200)),('tile_dance.png',(250,120,150),(90,190,235)),('tile_dark.png',(118,112,112),(74,72,78))):
        a=np.zeros((W,W,3),np.float32)
        for i in range(4):
            for j in range(4):
                a[i*256:(i+1)*256,j*256:(j+1)*256]=np.array(c1 if (i+j)%2==0 else c2)*rng.uniform(.96,1.03)
        for i in range(0,W,256): a[i:i+5]*=.72; a[:,i:i+5]*=.72
        a+=(noise(W,W,40)[...,None]-.5)*8; wr(n,a)
    # grama
    a=np.zeros((W,W,3),np.float32)+np.array([92,164,62]); a+=(noise(W,W,5)[...,None]-.5)*np.array([44,60,26])+(noise(W,W,130)[...,None]-.5)*np.array([34,38,16]); wr('grass.png',a)
    a=np.zeros((W,W,3),np.float32)+np.array([188,182,172])
    for i in range(0,W,256): a[i:i+6]*=.7; a[:,i:i+6]*=.7
    a+=(noise(W,W,6)[...,None]-.5)*14; wr('path.png',a)
    # relogio
    s,c=surf(512,512); c.drawCircle(256,256,250,P('ffffff'))
    for i in range(12): 
        an=i*math.pi/6; c.drawLine(256+math.sin(an)*200,256-math.cos(an)*200,256+math.sin(an)*232,256-math.cos(an)*232,P('22222a',16))
    c.drawLine(256,256,256-110,256-70,P('22222a',20)); c.drawLine(256,256,256+30,256-175,P('22222a',13)); c.drawCircle(256,256,18,P('d23a2a')); save(s,'clock.png')
    # letreiro
    s,c=surf(2048,420,'1d3d7a'); r=skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(18,18,2030,402),40,40); c.drawRRect(r,P('ffd23d',14)); text(c,'ESCOLA DAS REGRAS',1024,280,fit('ESCOLA DAS REGRAS',1850,230),P('ffffff')); save(s,'sign.png')
    # posteres
    cols=['ff5d5d','37b6ff','ffc233','7ddc6b','b07dff','ff8fc6']; T=['LEIA!','SILÊNCIO','2+2=4','CIÊNCIA','ARTE','REGRAS']
    for i in range(6):
        s,c=surf(420,560,'fffdf5'); c.drawRect(skia.Rect.MakeLTRB(20,20,400,380),P(cols[i])); random.seed(i)
        if i==0: 
            for k in range(4): c.drawRect(skia.Rect.MakeXYWH(90+k*62,120+k*14,50,220-k*14),P(cols[(k+1)%6]))
        elif i==1: c.drawCircle(210,200,120,P('ffffff')); c.drawCircle(210,200,120,P('d02020',24)); c.drawLine(130,120,290,280,P('d02020',24))
        elif i==2: c.drawPath(path(('M',210,70),('L',330,310),('L',90,310),('Z',)),P('ffffff',18)); 
        elif i==3: c.drawCircle(210,200,30,P('ffffff')); [ (c.save(),c.rotate(a_,210,200),c.drawOval(skia.Rect.MakeLTRB(80,155,340,245),P('ffffff',12)),c.restore()) for a_ in(0,60,120)]
        elif i==4: [c.drawCircle(120+random.random()*190,110+random.random()*180,34,P(cols[k])) for k in range(6)]
        else: [c.drawRect(skia.Rect.MakeXYWH(80,90+k*56,260,22),P('ffffff')) for k in range(5)]
        text(c,T[i],210,490,fit(T[i],360,90),P('1c1c26')); save(s,f'poster{i}.png')
    # placas de portas
    for i,(t,co) in enumerate((('SALA 1','2f7de0'),('SALA 2','8a4fd8'),('SALA 3','e8862a'),('?','8c1010'))):
        s,c=surf(512,220,co); c.drawRect(skia.Rect.MakeLTRB(12,12,500,208),P('ffffff',10)); text(c,t,256,158,fit(t,420,140),P('ffffff')); save(s,f'door{i}.png')
    s,c=surf(1024,300,'e8e2d0'); text(c,'QUEM DESOBEDECER',512,130,fit('QUEM DESOBEDECER',920,110),P('b01818')); text(c,'NUNCA MAIS VOLTA',512,250,fit('NUNCA MAIS VOLTA',920,110),P('17171c')); save(s,'warn.png')
    # janela noite / ceu
    H=1024; g=np.linspace(0,1,H)[:,None,None]; a=np.repeat((1-g)*np.array([64,150,236])+g*np.array([196,232,255]),64,1); wr('sky.png',a)
    a=np.repeat((1-g)*np.array([7,9,24])+g*np.array([44,40,84]),64,1); wr('sky_n.png',a)
def retratos():
    from faces import FN,DEF
    pal=['e8c09a','8d5a3a','f2d0b0','c98d62','f5dcc4','6d432b']; hr=['2a1a12','111111','c9862a','5a2d18','8a1f1f','3a3a44']; sh=['c0392b','2980b9','27ae60','8e44ad','d35400','16a085']
    for i in range(7):
        s,c=surf(512,640,'20283a'); g=skia.GradientShader.MakeRadial(skia.Point(256,300),380,[C('56617c'),C('161b28')]); q=skia.Paint(); q.setShader(g); c.drawRect(skia.Rect.MakeWH(512,640),q)
        fr=i==6
        skin='c98552' if fr else pal[i]; h='1d8f8a' if fr else hr[i]; t='f2b21c' if fr else sh[i]
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(76,430,436,700),40,40),P(t)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(136,140,376,440),70,70),P(skin))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(116,92,396,210),70,60),P(h)); 
        if not fr: c.drawRect(skia.Rect.MakeLTRB(116,150,156,330 if i%2 else 250),P(h)); c.drawRect(skia.Rect.MakeLTRB(356,150,396,330 if i%2 else 250),P(h))
        else: c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(104,180,408,214),14,14),P('156f6b'))
        ch='ami' if fr else f'al{i}'; draw(ch,dict(open=1.45,ps=.5,curve=-.9,brow=.9,mo=.55,mr=.7,ang=-.7,sweat=1 if fr else 0),'tex/_t.png',512)
        c.drawImageRect(skia.Image.open('tex/_t.png'),skia.Rect.MakeLTRB(132,170,380,418),skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear))
        save(s,f'ret{i}.png')
    s,c=surf(512,640,'0c0f18'); text(c,'?',256,430,F(360),P('8c1010')); save(s,'ret7.png')
    for i,t in enumerate(['LUCAS','BIA','CAIO','ANA','LEO','JOÃO','AMIGO','DECORAR']):
        s,c=surf(512,120,'c9a24a'); c.drawRect(skia.Rect.MakeLTRB(8,8,504,112),P('5a3c10',6)); text(c,t,256,86,fit(t,440,76),P('2a1a06')); save(s,f'nome{i}.png')
if __name__=='__main__':
    torso(); jeans()
    hair('hair_dec.png',[(78,26,5),(150,66,9),(178,90,14),(232,168,54)]); hair('hair_brown.png',[(24,12,8),(58,32,20),(84,50,30),(122,80,50)]); hair('hair_gray.png',[(36,36,42),(74,74,82),(104,104,114),(156,156,166)])
    hair('hair_black.png',[(20,17,26),(42,38,54),(62,56,78),(112,106,138)]); hair('hair_blond.png',[(120,76,16),(204,150,50),(232,186,84),(255,226,140)]); hair('hair_red.png',[(70,12,8),(140,34,20),(178,56,30),(226,104,60)])
    placa('regra1.png','REGRA 1',['É PROIBIDO','FALAR'],'d02a2a'); placa('regra2.png','REGRA 2',['NINGUÉM','PODE SENTAR'],'2a62d0'); placa('regra3.png','REGRA 3',['IMITE TODOS OS','MOVIMENTOS DO','PROFESSOR'],'d9761a')
    board('board1.png',[('SALA 1',800,250,190,'f3f3ea'),('SHHH...',800,520,230,'ffe27a')]); board('board2.png',[('SALA 2',800,250,190,'f3f3ea'),('DE PÉ!',800,520,230,'ffe27a')])
    board('board5.png',[('ÚLTIMA REGRA:',800,180,128,'ff8a7a'),('NÃO OLHE PARA',800,340,128,'f3f3ea'),('O PROFESSOR',800,500,128,'f3f3ea')],False,'10231f')
    misc(); retratos()
    # roupas dos coadjuvantes + rostos de alunos
    N=700
    s,c=surf(N,N,'f2b21c'); c.drawRect(skia.Rect.MakeLTRB(0,250,N,400),P('ffffff')); c.drawRect(skia.Rect.MakeLTRB(0,275,N,375),P('e4552b')); c.drawPath(path(('M',210,0),('Q',350,190,490,0),('Z',)),P('c98552')); c.drawPath(path(('M',200,0),('Q',350,215,500,0)),P('c98a10',22)); c.drawLine(300,95,290,215,P('ffffff',10)); c.drawLine(400,95,410,215,P('ffffff',10))
    c.drawPath(path(('M',150,640),('L',200,480),('L',500,480),('L',550,640),('Z',)),P('d99a12')); c.drawRect(skia.Rect.MakeLTRB(0,665,N,N),P('c98a10')); text(c,'10',350,372,F(110),P('ffffff')); save(s,'ami_front.png')
    s,c=surf(N,N,'2e2b33'); c.drawPath(path(('M',190,0),('L',510,0),('L',430,520),('L',270,520),('Z',)),P('6e1f2c')); c.drawPath(path(('M',235,0),('L',465,0),('L',350,330),('Z',)),P('f4f2ec')); c.drawPath(path(('M',318,30),('L',382,30),('L',372,80),('L',398,290),('L',350,345),('L',302,290),('L',328,80),('Z',)),P('b3202a')); c.drawLine(322,82,378,82,P('7d1019',6))
    for q in(0,1):
        c.save(); 
        if q: c.translate(N,0); c.scale(-1,1)
        c.drawPath(path(('M',150,0),('L',245,0),('L',330,520),('L',270,560),('L',165,250),('L',205,215),('L',140,150),('Z',)),P('3d3944')); c.drawPath(path(('M',150,0),('L',140,150),('L',205,215),('L',165,250),('L',270,560)),P('17151a',7)); c.restore()
    for y in(400,460): c.drawCircle(350,y,11,P('d8b25a'))
    c.drawLine(350,540,350,N,P('17151a',7)); c.drawCircle(372,600,13,P('d8b25a')); save(s,'prof_front.png')
    cs=['c0392b','2f7fd0','2fa866','8e4fd0','e07a22','19a08c','d84f8c','3a56c8']; sk=['e8c09a','8d5a3a','f2d0b0','c98d62','f5dcc4','6d432b','f0c8a4','b87a4e']
    for i in range(8):
        s,c=surf(N,N,cs[i]); c.drawPath(path(('M',230,0),('Q',350,150,470,0),('Z',)),P(sk[i])); c.drawPath(path(('M',220,0),('Q',350,175,480,0)),P('ffffff',16,a=210))
        if i%4==0: c.drawRect(skia.Rect.MakeLTRB(0,300,N,360),P('ffffff')); c.drawRect(skia.Rect.MakeLTRB(0,390,N,420),P('ffffff'))
        elif i%4==1: c.drawPath(path(('M',350,250),('L',385,350),('L',490,355),('L',405,420),('L',435,525),('L',350,465),('L',265,525),('L',295,420),('L',210,355),('L',315,350),('Z',)),P('ffe06a'))
        elif i%4==2: c.drawCircle(350,390,120,P('ffffff')); c.drawCircle(350,390,80,P(cs[i]))
        else: [c.drawLine(x,200,x,N,P('ffffff',10,a=120)) for x in range(40,N,90)]
        c.drawRect(skia.Rect.MakeLTRB(0,655,N,N),P('000000',a=40)); save(s,f'al_front{i}.png')
        draw(f'al{i}',dict(curve=.45),f'tex/al{i}_n.png',512); draw(f'al{i}',dict(curve=-.25,brow=.2),f'tex/al{i}_s.png',512); draw(f'al{i}',dict(open=1.3,ps=.7,brow=.7,mo=.35,mr=.9),f'tex/al{i}_o.png',512)
    draw('al0',dict(open=1.45,ps=.32,brow=1.5,ang=-.9,mo=1.35,mw=1.0,mr=.55,sweat=1,sy=.3),'tex/al0_o.png',512)
