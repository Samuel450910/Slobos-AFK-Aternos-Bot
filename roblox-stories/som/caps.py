import sys; sys.path.insert(0,'../proj')
import skia,numpy as np,math
from timeline import LN,LINES
# *palavra* = destaque ; numero = quantas palavras faladas o trecho cobre
Y,RD,TL,OR='FFD91A','FF4A3D','35E0C8','FF9A2E'
C={
'n1':(Y,[('NESSA ESCOLA,',2),('CADA SALA',2),('TINHA UMA|*REGRA DIFERENTE...*',4),('E QUEM|*DESOBEDECESSE*',3),('PODERIA|*NUNCA MAIS*|VOLTAR.',4)]),
'a1':(TL,[('AH, ISSO|DEVE SER',4),('*BRINCADEIRA!*',1)]),
'n2a':(Y,[('NA *PRIMEIRA*|SALA,',3),('NINGUÉM PODIA|*FALAR.*',3)]),
'p1':(RD,[('*SILÊNCIO!*',1)]),
'a2':(TL,[('AH...',1),('AH... AH...',1),('*ATCHIM!*',1)]),
'n2b':(Y,[('MAS O AMIGO|DE DECORAR',5),('ACABOU FAZENDO|*EXATAMENTE*',3),('O QUE|*NÃO DEVERIA.*',4)]),
'n3a':(Y,[('NA *SEGUNDA*|SALA,',3),('NINGUÉM PODIA|*SENTAR.*',3)]),
'n3b':(Y,[('E O AMIGO|DE DECORAR',5),('ESTAVA PRESTES|A COMETER',4),('*OUTRO ERRO.*',2)]),
'd3':(OR,[('*LEVANTA!*',1),('*LEVANTA!*',1)]),
'n4a':(Y,[('NA *TERCEIRA*|SALA,',3),('TODOS|PRECISAVAM',2),('*COPIAR*|OS MOVIMENTOS',3),('DO PROFESSOR.',2)]),
'n4b':(Y,[('MAS ELE|COMEÇOU A AGIR',5),('DE UM JEITO|*MUITO ESTRANHO.*',5)]),
'a4':(TL,[('*HA HA HA HA!*',1)]),
'd4':(OR,[('CARA,',1),('*FICA QUIETO!*',2)]),
'n5':(Y,[('MAS NA|*ÚLTIMA* SALA',4),('EXISTIA|UMA *REGRA*',3),('QUE NINGUÉM|*JAMAIS*',3),('TINHA CONSEGUIDO|*CUMPRIR.*',3)]),
'p5':(RD,[('VOCÊ PODE|*OLHAR AGORA.*',4)]),
'p6':(RD,[('*FINALMENTE...*',1),('ALGUÉM|CONSEGUIU',2),('*CHEGAR*|ATÉ AQUI.',3)]),
'n6':(Y,[('NAQUELE|MOMENTO,',2),('DECORAR|PERCEBEU',2),('QUE AQUELA|ESCOLA',3),('*ESCONDIA* ALGO',2),('*MUITO PIOR*',2),('DO QUE|*REGRAS.*',3)]),
}
EV=[]
for k,(col,ch) in C.items():
    w=LINES[k]['words']; i=0; L=[]
    for tx,n in ch: L.append([LN[k]+w[i][1]-.04,LN[k]+w[min(i+n,len(w))-1][2],tx,col,k]); i+=n
    assert i==len(w),(k,i,len(w))
    if k=='a2': L[1][0]=LN[k]+.92; L[2][0]=LN[k]+2.08; L[2][1]=15.0
    for q in range(len(L)-1): L[q][1]=L[q+1][0]
    L[-1][1]+=.28*(k!='a2'); EV+=L
EV.sort(key=lambda e:e[0]); EV[0][0]=0.0
for a,b in zip(EV,EV[1:]): a[1]=min(a[1],b[0])
for e in EV:
    if e[4]=='a1': e[1]=min(e[1],7.85)
    if e[4]=='d3': e[1]=min(e[1],25.8)
    if e[4]=='d4': e[1]=min(e[1],37.32)
FT=skia.Typeface.MakeFromName('Inter',skia.FontStyle(900,5,skia.FontStyle.kUpright_Slant))
def hx(h,a=255): return skia.Color(int(h[:2],16),int(h[2:4],16),int(h[4:],16),a)
CY={'default':1385}
def yfor(t): return 1485 if 17.36<=t<18.0 else 1725 if 56.08<=t<56.6 else 1650 if 50.9<=t<56.08 else 1385
def draw(t,W=1080,H=1920):
    e=next((e for e in EV if e[0]<=t<e[1]),None)
    if not e: return None
    a,b,tx,col,k=e; x=(t-a); s=np.interp(x,[0,.045,.09,.14],[.80,1.07,1.02,1.0]); al=np.interp(x,[0,.045],[.55,1])
    big=1.25 if tx in('*ATCHIM!*','*SILÊNCIO!*','*LEVANTA!*') else 1.0; ln=tx.split('|'); sz=104*big; f=skia.Font(FT,sz)
    plain=[l.replace('*','') for l in ln]; mw=max(f.measureText(p) for p in plain); lim=930
    if mw>lim: sz*=lim/mw; f=skia.Font(FT,sz)
    f.setEdging(skia.Font.Edging.kAntiAlias); f.setSubpixel(True)
    sf=skia.Surface(W,H); c=sf.getCanvas(); c.clear(0); cy=yfor(t); c.translate(W/2,cy); 
    jit=0
    if k in('a2','d3') and big>1: jit=6*math.exp(-x*7); c.translate(jit*math.sin(t*170),jit*math.cos(t*143))
    c.scale(s,s); lh=sz*1.10; y0=-(len(ln)-1)*lh/2+sz*.36
    def run(fn):
        for i,l in enumerate(ln):
            X=-f.measureText(plain[i])/2; hi=False
            for q,part in enumerate(l.split('*')):
                if part: fn(part,X,y0+i*lh,q%2==1); X+=f.measureText(part)
    sh=skia.Paint(AntiAlias=True,Color=hx('000000',int(120*al)),Style=skia.Paint.kStroke_Style,StrokeWidth=sz*.20,StrokeJoin=skia.Paint.kRound_Join,MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,7)); run(lambda p,X,y,h:c.drawString(p,X,y+8,f,sh))
    st=skia.Paint(AntiAlias=True,Color=hx('0A0A0F',int(255*al)),Style=skia.Paint.kStroke_Style,StrokeWidth=sz*.19,StrokeJoin=skia.Paint.kRound_Join); run(lambda p,X,y,h:c.drawString(p,X,y+3,f,st))
    run(lambda p,X,y,h:c.drawString(p,X,y,f,skia.Paint(AntiAlias=True,Color=hx(col if h else 'FFFFFF',int(255*al)))))
    return sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)   # nao pre-multiplicado
if __name__=='__main__':
    for e in EV: print(f'{e[0]:.2f}-{e[1]:.2f} {e[2]}')
