import json,os
FPS=24
A='/tmp/claude-0/s/214345447216/scratchpad/audio/'
SH=[('s1a',0.0),('s1b',3.3),('s1c',7.85),('s2a',8.6),('s2b',10.85),('s2c',11.85),('s2d',13.75),('s2e',15.2),('s2f',17.1),('s2g',18.0),('s3a',19.3),('s3b',21.5),('s3c',24.2),('s3d',25.8),('s3e',27.15),('s4a',28.2),('s4a2',30.0),('s4b',31.6),('s4c',33.2),('s4d',34.6),('s4e',37.05),('s5a',38.75),('s5b',41.35),('s5c',43.6),('s5d',45.4),('s5e',47.15),('s5f',48.6),('s6a',50.1),('s6b',50.9),('s6c',54.45),('s6d',56.6)]
END=59.2
LN=dict(n1=.25,a1=5.45,n2a=8.75,p1=10.85,a2=11.95,n2b=15.45,n3a=19.45,n3b=21.6,d3=24.25,n4a=28.3,n4b=31.7,a4=34.6,d4=35.85,n5=39.3,p5=45.5,p6=51.05,n6=54.6)
fr=lambda t:int(round(t*FPS))
def shots():
    r=[]
    for i,(k,s) in enumerate(SH):
        e=SH[i+1][1] if i+1<len(SH) else END; r.append((k,fr(s),fr(e)))
    return r
LINES=json.load(open(A+'lines.json')) if os.path.exists(A+'lines.json') else {}
ENV=json.load(open(A+'env.json')) if os.path.exists(A+'env.json') else {}
if __name__=='__main__':
    import soundfile as sf,numpy as np
    E={}
    for k in LN:
        a,sr=sf.read(A+f'fin/{k}.wav'); h=sr/FPS; n=int(len(a)/h)+1; e=[];b=[]
        for i in range(n):
            w=a[int(max(0,(i-.35)*h)):int((i+1.35)*h)]
            if len(w)<64: e.append(0);b.append(.5);continue
            X=np.abs(np.fft.rfft(w*np.hanning(len(w))))**2; f=np.fft.rfftfreq(len(w),1/sr); e.append(float(np.sqrt((w**2).mean()))); b.append(float(X[(f>1300)&(f<4500)].sum()/(X[(f>200)&(f<4500)].sum()+1e-9)))
        m=np.percentile(e,92); e=[float(min(1,x/m)) for x in e]; E[k]=dict(e=e,b=b)
    json.dump(E,open(A+'env.json','w'))
    prev=None
    for k,s in sorted(LN.items(),key=lambda q:q[1]): d=LINES[k]['dur']; print(k,s,round(s+d,2)); 
    print(len(shots()),shots()[-1])
