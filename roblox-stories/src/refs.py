"""folhas de referencia dos personagens (varios angulos e expressoes): refs.py render ; refs.py montar DIR"""
import sys, os, math, glob, runpy, numpy as np, cv2
W = os.environ['RB_WORK']; HERE = os.path.dirname(os.path.abspath(__file__))
if sys.argv[1] == 'render':
    import shots
    from shots import *
    def studio(e=1.):
        world('#8d9095', '#a2a5aa', '#7c7f84', .75*e); m = mat('piso', '#8a8d92', .7); g = Acc(); g.box((0, 0, -.25), (300, 300, .5), m); g.obj('piso')
        light('AREA', 'k', (-7, -13, 12), 1500*e, '#fff6ea', 6, target=(0, 0, 3)); light('AREA', 'r', (8, 9, 11), 1300*e, '#dfeaff', 5, target=(0, 0, 4)); light('AREA', 'p', (9, -11, 5), 380*e, '#eaf2ff', 7, target=(0, 0, 3))
    ANG = [0, 38, 90, 180, 0, 0, 0, 0]; EXPR = ['smirk']*5+['worry', 'fear', 'scream']
    @shot('refD', 0, 8/24, 'day')
    def _(C):
        studio(); d = C.dec(lambda t: EXPR[min(7, round(t*24))], False)
        for f in C.all():
            i = f-1; d.pose(f, (0, 0, 0), math.radians(ANG[i]), add(IDLE, dict(neck=(0, 0, 0))))
            if i < 4: C.cam.set(f, (0, -17, 3.6), (0, 0, 2.75), 62)
            else: C.cam.set(f, (.9, -8.5, 4.9), (0, 0, 4.55), 62)
    @shot('refI', 0, 5/24, 'day')
    def _(C):
        studio(.8); inv = IV.Invertido(W+'/inv.npz'); g = Acc(); g.box((0, 0, 14.2), (60, 60, .4), mat('teto', '#6d7075', .8)); g.obj('teto'); teto = lambda s: ((0, -s, 14), (0, -1, 0), (0, 0, -1))
        for f in C.all():
            IV.crawl(inv, f, 1.2, teto, head=(0, 0, 0), jaw=10, stride=6.4, height=1.6, wide=1.0); h = inv.headpos()
            C.cam.set(f, *[((0, -26, 9.0), (0, 0, 11.6), 64), ((-16, -20, 7.5), (1.3, -1.2, 11.6), 58), ((-26, -2.4, 8.6), (0, -2.4, 11.6), 54), ((13, 21, 6.5), (0, 0, 11.6), 62), ((h.x+1.0, h.y-6, h.z-.8), (h.x, h.y, h.z), 45)][f-1])
    sys.argv = ['render.py', 'refD', 'refI', '--res', '540', '--spp', '24', '--nomb', '--out', 'refs']; runpy.run_path(HERE+'/render.py', run_name='__main__')
else:
    import post, skia
    D = sys.argv[2]; L = lambda n: [post.fx(*post.load(p), 'day', out=(1080, 1920)) for p in sorted(glob.glob(f'{W}/refs/{n}/*.exr'))]; tf = skia.Typeface.MakeFromFile(W+'/LilitaOne-Regular.ttf')
    def sheet(rows, title, out):
        body = np.vstack([np.hstack(r) for r in rows]); h, w = body.shape[:2]; im = np.zeros((h+130, w, 4), np.uint8); im[...] = (24, 25, 28, 255); im[130:, :, :3] = body; im = im.copy(); s = skia.Surface(im); s.getCanvas().drawString(title, 40, 92, skia.Font(tf, 76), skia.Paint(AntiAlias=True, Color=skia.Color(255, 224, 38))); cv2.imwrite(out, im[..., 2::-1])
    r = lambda x, h0=0, h1=1920: cv2.resize(x[h0:h1], (540, round((h1-h0)/2)), interpolation=cv2.INTER_AREA)
    d = L('refD'); sheet([[r(x) for x in d[:4]], [r(x, 330, 1590) for x in d[4:8]]], 'DECORAR', D+'/personagem_decorar.png'); i = L('refI'); sheet([[r(x, 240, 1680) for x in i]], 'O INVERTIDO', D+'/personagem_invertido.png')
