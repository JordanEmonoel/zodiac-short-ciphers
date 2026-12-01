import numpy as np
from PIL import Image
a = np.asarray(Image.open("mapimg/zodiac_map.jpg").convert("L")).astype(float)
def track(get, ts, lo, hi):
    pts = []
    for t in ts:
        prof = get(t)[lo:hi]
        i = int(np.argmin(prof))
        if prof[i] < np.median(prof) - 40:
            # sub-pixel: centroide da escuridao em +-2
            w = np.clip(np.median(prof) - prof[max(i-2,0):i+3], 0, None)
            pts.append((t, lo + max(i-2,0) + (w * np.arange(len(w))).sum() / w.sum()))
    pts = np.array(pts); t, u = pts[:, 0], pts[:, 1]
    for _ in range(3):
        k = np.polyfit(t, u, 1); r = u - np.polyval(k, t); keep = np.abs(r) < max(2.5 * r.std(), 0.8)
        t, u = t[keep], u[keep]
    k = np.polyfit(t, u, 1); r = u - np.polyval(k, t)
    return np.degrees(np.arctan(k[0])), r.std(), len(t), np.polyval(k, [t.min(), t.max()])
print("moldura de cima  (y em funcao de x): %+.3f graus, residuo %.2f px, %d pontos, y nas pontas %s" % track(lambda x: a[:, x], range(30, 840, 3), 8, 20))
print("moldura direita (x em funcao de y): %+.3f graus, residuo %.2f px, %d pontos, x nas pontas %s" % track(lambda y: a[y, :], range(30, 1030, 3), 852, 874))
print("moldura de baixo (y em funcao de x): %+.3f graus, residuo %.2f px, %d pontos, y nas pontas %s" % track(lambda x: a[:, x], range(400, 840, 3), 1032, 1048))
