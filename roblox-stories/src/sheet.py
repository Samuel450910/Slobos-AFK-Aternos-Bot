"""folha de contato: sheet.py saida.png plano... (le exr de preview)"""
import sys, glob, os, numpy as np, cv2, post, re
W = os.environ['RB_WORK']; src = open(os.path.dirname(os.path.abspath(__file__))+'/shots.py').read(); LK = dict(re.findall(r"@shot\('(s\d+)', [\d.]+, [\d.]+, '(\w+)'", src)); rows = []
for n in sys.argv[2:]:
    im = [post.fx(*post.load(p), LK[n], out=None) for p in sorted(glob.glob(f'{W}/prev/{n}/*.exr'))]
    for i in im: cv2.putText(i, n, (6, 24), 0, .7, (255, 255, 0), 2)
    rows.append(np.hstack(im))
m = max(len(r) for r in rows); per = int(os.environ.get('PER', 3)); R = [np.hstack(rows[i:i+per]) for i in range(0, len(rows), per)]; wd = max(r.shape[1] for r in R); R = [np.pad(r, ((0, 0), (0, wd-r.shape[1]), (0, 0))) for r in R]
cv2.imwrite(sys.argv[1], np.vstack(R)[..., ::-1])
