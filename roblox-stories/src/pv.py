"""previa rapida: pv.py saida.png s01:.1,.5 s03:.2 ...  (RES, SPP)"""
import sys, subprocess, os, glob, re, shutil, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
W = os.environ['RB_WORK']; H = os.path.dirname(os.path.abspath(__file__)); D = 'pv%d' % os.getpid(); R = os.environ.get('RES', '270'); P = os.environ.get('SPP', '6')
def go(a):
    n, at = a.split(':'); r = subprocess.run([sys.executable, H+'/render.py', n, '--res', R, '--spp', P, '--at', at, '--out', D], capture_output=True, text=True); e = [l for l in (r.stdout+r.stderr).splitlines() if 'Error' in l and 'CUEW' not in l or 'line ' in l]; print(n, *(e or [l for l in r.stdout.splitlines() if l.startswith('RB')][-1:]), flush=True)
with ThreadPoolExecutor(int(os.environ.get('J', 3))) as p: list(p.map(go, sys.argv[2:]))
import post; LK = dict(re.findall(r"@shot\('(s\d+)'[^\n]*?'(\w+)'[,)]", open(H+'/shots.py').read())); im = []
for a in sys.argv[2:]:
    n = a.split(':')[0]
    for f in sorted(glob.glob(f'{W}/{D}/{n}/*.exr')): i = post.fx(*post.load(f), LK[n], out=None); i = np.ascontiguousarray(i); cv2.putText(i, n, (6, 24), 0, .7, (255, 255, 0), 2); im.append(i)
per = int(os.environ.get('PER', 8)); rows = [np.hstack(im[i:i+per]) for i in range(0, len(im), per)]; w = max(r.shape[1] for r in rows); cv2.imwrite(sys.argv[1], np.vstack([np.pad(r, ((0, 0), (0, w-r.shape[1]), (0, 0))) for r in rows])[..., ::-1]); shutil.rmtree(f'{W}/{D}')
