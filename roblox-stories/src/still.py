"""quadros finalizados a partir de previas: still.py saida.png pasta s01:.5 s03:.2 ... (usa o quadro renderizado mais proximo)"""
import sys, cv2, numpy as np, finish as F, tempo as TP
from concurrent.futures import ProcessPoolExecutor
def go(a): n, x = a.split(':'); b = TP.TL[n]; return cv2.resize(F.frame(min(b[3]-1, round(b[2]+float(x)*(b[3]-b[2]))), sys.argv[2]), (360, 640), interpolation=cv2.INTER_AREA)
if __name__ == '__main__':
    with ProcessPoolExecutor(3) as p: im = list(p.map(go, sys.argv[3:]))
    k = 7; R = [np.hstack(im[i:i+k]) for i in range(0, len(im), k)]; w = max(r.shape[1] for r in R); cv2.imwrite(sys.argv[1], np.vstack([np.pad(r, ((0, 0), (0, w-r.shape[1]), (0, 0))) for r in R])[..., ::-1])
