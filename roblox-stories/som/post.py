import sys,os,subprocess,numpy as np,cv2,math
sys.path.insert(0,'../proj'); import caps
from timeline import SH,END,FPS,shots
cv2.setNumThreads(1); F='../proj/frames/'; W,H=1080,1920; SS=shots(); ST=dict(SH); TOT=int(round(60.6*FPS)); OUT=36  # 24 fps x 1,5
def loc(n):
    for k,a,b in SS:
        if a<=n<b: return k,n-a
    return SS[-1][0],SS[-1][2]-SS[-1][1]-1
# grade por cena: ganho, gama, saturacao, vinheta, bloom
G={'s5e':(1.12,1.12,1.08,.28,.18),'s5c':(1.22,1.16,1.10,.28,.24),'s1':(1.16,1.03,1.20,.16,.20),'s2':(1.05,.97,1.14,.20,.09),'s3':(1.15,1.03,1.20,.18,.16),'s4':(1.22,1.10,1.12,.22,.26),'s5':(1.30,1.16,1.10,.30,.34),'s6':(1.24,1.10,1.10,.28,.32),'s6d':(1.30,1.16,1.14,.26,.42),'s6c':(1.22,1.12,1.10,.30,.24)}
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); R2=((xx/W-.5)**2*1.1+(yy/H-.48)**2*1.0); R2/=R2.max()
FL=[(14.09,.75,(255,255,255),.16),(26.30,.42,(60,40,255),.30),(27.31,.35,(255,255,255),.12),(37.63,.40,(40,30,255),.35),(50.98,.55,(255,235,220),.14),(51.14,.35,(255,235,220),.10),(54.45,.60,(255,255,255),.14),(56.07,.28,(60,40,255),.25)]
def frame(n):
    t=n/FPS; k,i=loc(n); p=f'{F}{k}/{i:04d}.png'; im=cv2.imread(p)
    if im is None: return None
    g=G.get(k,G[k[:2]]); x=im.astype(np.float32)/255
    x=np.power(np.clip(x,0,1),1/g[1])*g[0]; x=np.where(x>.8,.8+.2*np.tanh((x-.8)/.2),x)          # ombro suave
    x=x+(x-x*x*(3-2*x))*-.22                                                                        # contraste em S
    l=(x@np.float32([.114,.587,.299]))[...,None]; x=l+(x-l)*g[2]
    s=cv2.resize(x,(W//4,H//4),interpolation=cv2.INTER_AREA); b=np.clip(s-.72,0,1)*1.6; b=cv2.GaussianBlur(b,(0,0),9)+.6*cv2.GaussianBlur(b,(0,0),26); x=x+g[4]*cv2.resize(b,(W,H),interpolation=cv2.INTER_LINEAR)
    x*=(1-g[3]*R2)[...,None]; bl=cv2.GaussianBlur(x,(0,0),1.1); x=x+.35*(x-bl)
    for a,s0,c,d in FL:
        q=t-a+1/FPS/2
        if 0<=q<d: w=s0*(1-q/d); x=x*(1-w)+np.float32(c)/255*w
    fd=float(np.clip((t-58.90)/.22,0,1)) if t>58.9 else 0
    x=x*(1-fd); x=np.clip(x,0,1)*255
    o=caps.draw(t)
    if t>=59.02: o=fim(t)
    if o is not None: a=o[...,3:4].astype(np.float32)/255; x=x*(1-a)+o[...,2::-1].astype(np.float32)*a
    x+=(np.random.default_rng(n).random((H,W,1),np.float32)-.5)*1.4
    return np.clip(x+.5,0,255).astype(np.uint8)
def fim(t):
    import skia
    q=t-59.02; al=float(np.interp(q,[0,.12,1.30,1.56],[0,1,1,0])); s=float(np.interp(q,[0,.10,.18],[1.25,.98,1.0])); f=skia.Font(caps.FT,190); sf=skia.Surface(W,H); c=sf.getCanvas(); c.clear(0); c.translate(W/2,H/2); c.scale(s,s); f.setEdging(skia.Font.Edging.kAntiAlias)
    c.drawString('FIM',-f.measureText('FIM')/2,68,f,skia.Paint(AntiAlias=True,Color=caps.hx('FFFFFF',int(255*al)))); return sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
if __name__=='__main__':
    if sys.argv[1]=='still':
        for q in sys.argv[2:]:
            n=int(round(float(q)*FPS)); x=frame(n)
            if x is not None: cv2.imwrite(f'st_{n:04d}.png',x)
            else: print('falta',q,loc(n))
    else:
        from multiprocessing import Pool
        out=sys.argv[2]; a,b=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,TOT)
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(OUT),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','36',out],stdin=subprocess.PIPE)
        with Pool(4) as P:
            for i,x in enumerate(P.imap(frame,range(a,b),chunksize=2)):
                assert x is not None,('quadro ausente',a+i,loc(a+i)); ff.stdin.write(x.tobytes())
        ff.stdin.close(); ff.wait(); print('ok',out,b-a)
