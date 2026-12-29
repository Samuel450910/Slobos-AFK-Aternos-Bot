import soundfile as sf,numpy as np,subprocess,sys
a,sr=sf.read('fin/n6.wav')
# (inicio,fim,fator)
def mk(segs,out,g=1.35):
    pts=[(0,0)]; off=0; last=0
    for s,e,k in segs: pts.append((s,s+off)); off+=(e-s)*(k-1); pts.append((e,e+off))
    n=len(a)/sr; pts.append((n,n+off))
    x=a.copy(); s,e,_=segs[0]; i0,i1=int(s*sr),int(e*sr); env=np.ones(len(x)); env[i0:i1]=g; ker=np.hanning(int(.02*sr)); ker/=ker.sum(); env=np.convolve(np.pad(env,len(ker),mode='edge'),ker,'same')[len(ker):-len(ker)]; x*=env
    sf.write('_t.wav',x,sr); open('_m.txt','w').write('\n'.join(f'{int(p*sr)} {int(q*sr)}' for p,q in pts[1:-1]))
    subprocess.run(['rubberband','-q','--fine','-D',str(n+off),'-M','_m.txt','_t.wav',out],check=True)
mk([(2.425,2.485,2.0),(2.505,2.575,1.35)],'n6_A.wav'); mk([(2.425,2.485,2.6),(2.505,2.575,1.6)],'n6_B.wav',1.5); mk([(2.425,2.485,3.2),(2.505,2.575,1.3)],'n6_C.wav',1.6)
