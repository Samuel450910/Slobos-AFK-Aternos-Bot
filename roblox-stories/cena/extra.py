import sys; sys.argv=['x','--','full']; src=open('/tmp/claude-0/s/214345447216/scratchpad/proj/render.py').read().split('TT=os')[0]; exec(src)
import os
for f in range(54,80):
    p=ROOT+f'frames/s6d/{f:04d}.png'
    if os.path.exists(p): os.remove(p)
go('s6d',range(54,80),ROOT+'frames/{name}/{f:04d}.png',1080,1920,3)
