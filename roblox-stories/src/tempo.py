"""Linha do tempo da versao 2: cada plano foi animado em um tempo 'velho' e toca ~1,5x mais rapido.
TL: plano -> (inicio velho, fim velho, fim novo). novo(t)/velho(t) convertem instantes globais."""
import bisect, os
VEL = float(os.environ.get("VEL", 1))                               # velocidade do video final: os mesmos quadros, tocados mais rapido (som refeito no tempo certo)
FPS = 24*VEL; BPM = 128; Q0 = 60/BPM/2; Q = Q0/VEL                                   # cortes caem em meia batida (0,234 s)
_T = [('s01', 0, 3.1, 9), ('s02', 3.1, 4.6, 13), ('s03', 4.6, 8.1, 23), ('s04', 8.1, 10.9, 31), ('s05', 10.9, 13.6, 39), ('s06', 13.6, 15.75, 45), ('s07', 15.75, 18.1, 52), ('s08', 18.1, 20.2, 58),
      ('s09', 20.2, 23.35, 67), ('s10', 23.35, 25.6, 73), ('s11', 25.6, 28.1, 80), ('s12', 28.1, 29.55, 84), ('s13', 29.55, 30.35, 86), ('s14', 30.35, 31.2, 88), ('s15', 31.2, 34.35, 97), ('s16', 34.35, 38.0, 107),
      ('s17', 38.0, 39.6, 112), ('s18', 39.6, 41.45, 117), ('s19', 41.45, 43.65, 123), ('s20', 43.65, 44.6, 126), ('s21', 44.6, 45.4, 128), ('s22', 45.4, 47.4, 134), ('s23', 47.4, 49.35, 140), ('s24', 49.35, 50.55, 144),
      ('s25', 50.55, 51.7, 147), ('s26', 51.7, 53.25, 152), ('s27', 53.25, 54.15, 155), ('s28', 54.15, 55.5, 159), ('s29', 55.5, 57.95, 166), ('s30', 57.95, 60.8, 174), ('s31', 60.8, 63.0, 180), ('s32', 63.0, 65.1, 186),
      ('s33', 65.1, 67.45, 193), ('s34', 67.45, 69.6, 201), ('s35', 69.6, 70.5, 204)]                 # ultimo numero: fim em meias batidas
TL = {}; _f = 0
for n, a, b, q in _T: _g = round(q*Q0*24); TL[n] = (a, b, _f, _g); _f = _g
F_END = _f; F_TOT = F_END+11                                        # corte seco para o preto (0,46 s) e fim
_A = [v[0] for v in TL.values()]+[70.5]; _B = [v[2]/FPS for v in TL.values()]+[F_END/FPS]
def _m(t, X, Y): i = min(max(bisect.bisect_right(X, t)-1, 0), len(X)-2); return Y[i]+(t-X[i])*(Y[i+1]-Y[i])/(X[i+1]-X[i])
def novo(t): return _m(t, _A, _B) if t < _A[-1] else _B[-1]+t-_A[-1]
def velho(t): return _m(t, _B, _A)
if __name__ == '__main__':
    for n, (a, b, f, g) in TL.items(): print(n, '%6.2f-%6.2f  %.2fs  x%.2f' % (f/FPS, g/FPS, (g-f)/FPS, (b-a)/((g-f)/FPS)))
    print('total', F_TOT/FPS)
