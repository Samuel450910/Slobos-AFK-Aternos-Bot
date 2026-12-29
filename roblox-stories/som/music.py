import mido,subprocess,numpy as np,soundfile as sf,random
SF2='/usr/share/sounds/sf2/FluidR3_GM.sf2'; SR=48000
def render(name,notes,progs,dur,bpm=120,gain=.6,vols={}):
    """notes: (ch,t_seg,dur_seg,nota,vel); tempo em segundos"""
    m=mido.MidiFile(ticks_per_beat=1000); tr=mido.MidiTrack(); m.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=1000000))
    for ch,p in progs.items(): tr.append(mido.Message('program_change',channel=ch,program=p,time=0)); tr.append(mido.Message('control_change',channel=ch,control=7,value=vols.get(ch,100),time=0)); tr.append(mido.Message('control_change',channel=ch,control=91,value=45,time=0))
    ev=[]
    for ch,t,d,n,v in notes: ev.append((max(0,t),1,ch,n,max(1,min(127,int(v))))); ev.append((max(0,t)+d,0,ch,n,0))
    ev.sort(key=lambda e:(e[0],e[1])); last=0
    for t,on,ch,n,v in ev:
        k=int(round(t*1000)); tr.append(mido.Message('note_on' if on else 'note_off',channel=ch,note=n,velocity=v,time=k-last)); last=k
    m.save(name+'.mid'); subprocess.run(['fluidsynth','-ni','-q','-g',str(gain),'-r',str(SR),'-F',name+'.wav',SF2,name+'.mid'],check=True,capture_output=True)
    a,_=sf.read(name+'.wav'); n=int(dur*SR); a=np.pad(a,((0,max(0,n-len(a))),(0,0)))[:n]; sf.write(name+'.wav',a,SR); return a
R=random.Random(3); D=9
def swing(b,i): return b
# ---------- A: abertura divertida (0-7.85) 132 bpm, do maior
b=60/132; N=[]; ch=[(48,[60,64,67]),(45,[60,64,69]),(41,[60,65,69]),(43,[59,62,67])]
mel=[(0,76),(.5,79),(1,84),(1.5,79),(2,81),(2.75,79),(3.25,76),(4,72),(4.5,76),(5,79),(5.5,76),(6,74),(6.5,72),(7,74),(7.5,71),(8,72),(8.5,76),(9,81),(9.5,84),(10,83),(10.5,81),(11,79),(12,77),(12.5,79),(13,81),(13.5,79),(14,77),(14.5,76),(15,74),(16,84),(16.5,83),(17,84)]
for q in range(18):
    r,c=ch[(q//2)%4]; t=q*b
    N+=[(1,t,b*.8,r-12+(7 if q%2 else 0),105)]; N+=[(0,t+b*.5,b*.3,n,78) for n in c]; N+=[(2,t+b*k/2,b*.4,c[(q*2+k)%3]+12,58) for k in range(2)]
    N+=[(D,t,.1,36,100 if q%2==0 else 60),(D,t+b/2,.1,42,60),(D,t,.1,42,50)]
    if q%2: N+=[(D,t,.1,39,92),(D,t,.1,38,60)]
    if q%4==3: N+=[(D,t+b*.75,.1,36,70)]
for m,n in mel: N.append((3,m*b,b*.45,n,96)); N.append((4,m*b,b*.45,n-12,60))
render('mA',N,{0:24,1:32,2:12,3:78,4:45,D:0},8.4,vols={3:88,0:90})
# ---------- B: na ponta dos pes (sala 1), 112 bpm, la menor pizzicato + fagote
def sneaky(T,bpm,key=57,clar=71,seed=0):
    b=60/bpm; N=[]; pat=[0,None,3,None,7,None,3,2]; pat2=[0,None,-1,None,-2,None,-5,None]; k=0; t=0
    while t<T:
        s=k%16; p=(pat if (k//8)%2==0 else pat2)[k%8]
        if p is not None: N.append((0,t,b*.3,key+p,92)); N.append((1,t,b*.25,key-12+p,78))
        if k%2==0: N.append((D,t,.05,75 if k%4 else 76,46))
        if k%8==4: N.append((D,t,.08,37,56))
        t+=b/2; k+=1
    ph=[(0,12),(.5,15),(1,14),(1.5,12),(2,11),(3,7),(4,8),(4.5,11),(5,14),(6,12)]
    t0=0
    while t0<T:
        for m,n in ph:
            if t0+m*b<T: N.append((2,t0+m*b,b*.35,key+n,80))
        t0+=8*b
    return N
render('mB',sneaky(5.45,112),{0:45,1:43,2:70,D:0},6.2,vols={2:80})
# ---------- C: sala 2, 118 bpm, re menor, clarinete + marimba
render('mC',sneaky(6.4,118,62),{0:45,1:32,2:71,3:12,D:0},7.2,vols={2:78})
# ---------- D: danca (sala 3) 120 bpm exatos (0.5 s por batida), vai ficando estranha apos 3.4 s
N=[]; b=.5; ch=[(38,[65,69,74]),(43,[65,71,74]),(36,[64,67,72]),(45,[64,69,73])]; lead=[74,77,81,77,79,74,77,72]
for q in range(19):
    t=q*b; w=max(0,(q-7)/12); r,c=ch[(q//2)%4]; sh=int(round(w*6)); det=lambda:R.choice([0,0,1,-1]) if w>.25 else 0
    N+=[(0,t,.18,r+sh,110),(0,t+.25,.12,r+12+sh,95),(0,t+.375,.1,r+7+sh,80)]; N+=[(1,t+.25,.13,n+sh+det(),84) for n in c]
    N+=[(D,t,.1,36,118),(D,t+.25,.1,46 if q%2 else 42,70),(D,t+.125,.1,42,48),(D,t+.375,.1,42,48)]
    if q%2: N+=[(D,t,.1,39,100),(D,t,.1,40,84)]
    for h in range(2): N.append((2,t+h*.25,.16,lead[(q*2+h)%8]+sh+det(),92))
    if w>.1: N+=[(3,t+h*.125,.1,86+sh+((h*5+q)%7),40+w*50) for h in range(4)]
render('mD',N,{0:38,1:7,2:80,3:14,D:0},9.6,vols={2:66,1:92,3:76})
# ---------- E: suspense (38.75-50.36): drone, cordas tremolo, caixa de musica, coral
N=[(0,0,11.6,26,96),(0,0,11.6,33,70),(1,0,4.6,62,46),(1,0,4.6,63,40),(1,4.6,3.6,63,54),(1,4.6,3.6,66,50),(1,8.2,3.4,68,72),(1,8.2,3.4,69,70),(1,9.6,2.0,74,80),(1,9.6,2.0,75,80),(3,2.4,6,50,48),(3,2.4,6,53,42),(3,8.2,3.4,56,64),(3,8.2,3.4,62,60)]
mb=[(.5,86),(.95,89),(1.4,85),(2.3,86),(2.75,81),(4.7,86),(5.15,89),(5.6,85),(6.0,80),(8.6,86),(9.0,85),(9.4,86),(9.75,85),(10.05,86),(10.3,85),(10.52,86),(10.72,85),(10.9,86),(11.05,85),(11.18,86),(11.3,85)]
for t,n in mb: N.append((2,t,.9,n,78 if t<8 else 62+(t-8)*12))
render('mE',N,{0:48,1:44,2:10,3:52},11.61,vols={0:100,1:82,2:92,3:92},gain=.7)
# ---------- F: revelacao (54.45-59) cordas graves + coral + piano grave
N=[(0,0,4.0,26,112),(0,0,4.0,38,96),(1,0,4.0,57,76),(1,0,4.0,58,72),(2,0,4.0,50,82),(2,0,4.0,56,74),(3,0,2.5,24,120),(3,0,2.5,25,110),(3,1.62,2.4,21,126),(3,1.62,2.4,22,120)]+[(4,t,1.,n,72) for t,n in((2.2,86),(2.65,89),(3.1,85))]+[(3,4.13,2.0,21,127),(3,4.13,2.0,22,124),(3,4.13,2.0,33,120)]
render('mF',N,{0:48,1:44,2:52,3:0,4:10},7,vols={1:88,2:104,4:80},gain=.75)
# ---------- stings
render('stA',[(0,0,.5,n,120) for n in(38,50,57,62,63)]+[(0,.28,1.4,n,127) for n in(33,45,56,63,68,69)]+[(1,.28,1.3,n,120) for n in(33,45,56)]+[(D,.28,1,49,90),(D,.28,.5,36,120)],{0:55,1:61,D:0},2.6,gain=.7)
render('stB',[(0,0,.9,n,127) for n in(74,75,80,81,86,87)]+[(1,0,.6,n,120) for n in(26,27)],{0:48,1:0},1.8,gain=.7)
render('boing',[(0,0,.25,48,110),(0,.09,.3,60,90)],{0:32},.8)
import os
for f in sorted(os.listdir('.')):
    if f.endswith('.wav'): a,s=sf.read(f); print(f,round(len(a)/s,2),'pico',round(float(abs(a).max()),2),'rms',round(20*np.log10(np.sqrt((a**2).mean())+1e-9),1))
