import numpy as np
blue = np.load("mapwork/blue.npy")
H, W = blue.shape
def centroids_rows(x_lo, x_hi, ys):
    out = []
    for y in ys:
        xs = np.nonzero(blue[y, x_lo:x_hi])[0]
        if 2 <= len(xs) <= 12: out.append((y, x_lo + xs.mean()))
    return np.array(out)
def centroids_cols(y_lo, y_hi, xs):
    out = []
    for x in xs:
        ys = np.nonzero(blue[y_lo:y_hi, x])[0]
        if 2 <= len(ys) <= 12: out.append((x, y_lo + ys.mean()))
    return np.array(out)
# extensao do braco horizontal
row = blue[316:332].any(axis=0)
xs = np.nonzero(row)[0]
runs = np.split(xs, np.nonzero(np.diff(xs) > 3)[0] + 1)
print("trechos azuis na faixa do braco horizontal:", [(r[0], r[-1]) for r in runs if len(r) > 5])
col = blue[:, 708:724].any(axis=1)
ys_ = np.nonzero(col)[0]
runs = np.split(ys_, np.nonzero(np.diff(ys_) > 3)[0] + 1)
print("trechos azuis na faixa do braco vertical:", [(r[0], r[-1]) for r in runs if len(r) > 5])

def linfit(t, u):
    A = np.vstack([t, np.ones_like(t)]).T
    coef, res, *_ = np.linalg.lstsq(A, u, rcond=None)
    resid = u - A @ coef
    s2 = resid.var(ddof=2)
    cov = s2 * np.linalg.inv(A.T @ A)
    return coef, np.sqrt(np.diag(cov)), resid.std()
cx0, cy0 = 716, 323
# braco vertical: x(y); fora do circulo (|y-cy|>44 ou <28), sem ponta da seta (y>262), sem o "6" (y<400)
ys = [y for y in range(262, 400) if not (28 <= abs(y - cy0) <= 44) and abs(y - cy0) > 8]
v = centroids_rows(cx0 - 10, cx0 + 10, ys)
(cv, sv, rv) = linfit(v[:, 0], v[:, 1])
# braco horizontal: y(x); sem o 9 e o 3
xs = [x for x in range(640, 784) if not (28 <= abs(x - cx0) <= 44) and abs(x - cx0) > 8]
h = centroids_cols(cy0 - 9, cy0 + 9, xs)
(ch, sh, rh) = linfit(h[:, 0], h[:, 1])
av = np.degrees(np.arctan(cv[0]))   # dx/dy: positivo = topo para a esquerda (y cresce para baixo)
ah = np.degrees(np.arctan(ch[0]))   # dy/dx: positivo = direita para baixo
print(f"braco vertical: {len(v)} linhas; inclinacao dx/dy {cv[0]:+.4f} +- {sv[0]:.4f} -> topo girado {-av:+.2f} +- {np.degrees(sv[0]):.2f} graus (horario +); residuo {rv:.2f} px")
print(f"braco horizontal: {len(h)} colunas; dy/dx {ch[0]:+.4f} +- {sh[0]:.4f} -> giro {ah:+.2f} +- {np.degrees(sh[0]):.2f} graus (horario +); residuo {rh:.2f} px")
# centro = intersecao
# x = cv0*y + cv1 ; y = ch0*x + ch1
y = (ch[0] * cv[1] + ch[1]) / (1 - ch[0] * cv[0]); x = cv[0] * y + cv[1]
print(f"centro da cruz (intersecao): x {x:.1f}, y {y:.1f}; angulo entre os bracos {90 + (-av) - ah:.2f} graus")
# circulo: pixels azuis num anel, longe dos bracos
Y, X = np.nonzero(blue)
d = np.hypot(X - x, Y - y)
ang = np.degrees(np.arctan2(Y - y, X - x)) % 90
m = (d > 26) & (d < 46) & (ang > 15) & (ang < 75)
Xm, Ym = X[m].astype(float), Y[m].astype(float)
A = np.vstack([Xm, Ym, np.ones_like(Xm)]).T
bb = Xm**2 + Ym**2
c, *_ = np.linalg.lstsq(A, bb, rcond=None)
ccx, ccy = c[0] / 2, c[1] / 2
R = np.sqrt(c[2] + ccx**2 + ccy**2)
rr = np.hypot(Xm - ccx, Ym - ccy)
# bootstrap do raio
rng = np.random.default_rng(1); Rb = []
for _ in range(500):
    i = rng.integers(0, len(Xm), len(Xm))
    cb, *_ = np.linalg.lstsq(A[i], bb[i], rcond=None)
    Rb.append(np.sqrt(cb[2] + (cb[0]/2)**2 + (cb[1]/2)**2))
print(f"circulo: {m.sum()} px; centro {ccx:.1f}, {ccy:.1f}; raio (linha central) {R:.2f} px (bootstrap dp {np.std(Rb):.2f}); espessura da tinta ~ {2*rr.std():.1f} px")
# elipse? raio por quadrante
for q in range(4):
    a_ = (np.degrees(np.arctan2(Ym - ccy, Xm - ccx)) % 360) // 90 == q
    print(f"   quadrante {q}: raio medio {rr[a_].mean():.2f} px ({a_.sum()} px)")
np.save("mapwork/meas.npy", np.array([x, y, R, np.std(Rb), -av, np.degrees(sv[0]), ah, np.degrees(sh[0]), ccx, ccy]))
