import sys; sys.path.insert(0,'/tmp/claude-0/s/214345447216/scratchpad/proj')
from shots import *
import time
EXP=dict(s1=.35,s2=.55,s3=.45,s4=.35,s5=.7,s6=.6)
a=sys.argv[sys.argv.index('--')+1:]; mode=a[0]
def go(name,frames,out,w,h,spp):
    reset(); setup(w,h,spp,exposure=EXP.get(name[:2],.3),look='AgX - Punchy'); c=cam(); c.data.clip_start=.05; c.data.clip_end=400; t0=time.time(); u=SHOT[name](c); s=bpy.context.scene; print('BUILD',name,round(time.time()-t0,1),flush=True)
    for f in frames:
        o=out.format(name=name,f=f)
        if mode=='full' and os.path.exists(o): continue
        t=f/FPS; t1=time.time(); u(t,ST[name]+t); s.render.filepath=o; bpy.ops.render.render(write_still=True); print('F',name,f,round(time.time()-t1,2),flush=True)
TT=os.environ.get('TT'); SL={k:(s,e) for k,s,e in shots()}
if mode=='test':   # test shot:frac,frac ...
    for q in a[2:]:
        n,fr_=q.split(':'); N=SL[n][1]-SL[n][0]; go(n,[min(N-1,int(float(x)*N)) for x in fr_.split(',')],ROOT+'../bench/t_{name}_{f:03d}.png',360,640,int(a[1]))
else:
    for n in (a[1:] or [k for k,_,_ in shots()]):
        os.makedirs(ROOT+'frames/'+n,exist_ok=True); go(n,range(SL[n][1]-SL[n][0]) if not TT else [3,20],ROOT+('frames/{name}/{f:04d}.png' if not TT else '../bench/full_{name}_{f}.png'),int(os.environ.get('RW','1080')),int(os.environ.get('RH','1920')),int(os.environ.get('SPP','2' if n[:2] in('s2','s3','s4') else '3')))
