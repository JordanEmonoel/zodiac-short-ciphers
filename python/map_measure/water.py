import numpy as np
from PIL import Image
a = np.asarray(Image.open("mapimg/zodiac_map.jpg").convert("RGB")).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
ink = (b - r > 60) & (b - g > 30)
water = (b - r > 15) & (b - g > 3) & (r > 100) & ~ink
# suaviza: maioria numa janela 9x9 (tira texto, estradas e rotulos dentro da agua)
k = 9
W = water.astype(float)
pad = np.pad(W, k // 2, mode="edge")
cs = pad.cumsum(0).cumsum(1)
cs = np.pad(cs, ((1, 0), (1, 0)))
H, Wd = W.shape
frac = (cs[k:k + H, k:k + Wd] - cs[:H, k:k + Wd] - cs[k:k + H, :Wd] + cs[:H, :Wd]) / (k * k)
wm = frac > 0.5
inside = np.zeros_like(wm); inside[12:1046, 8:862] = True
wm &= inside
np.save("mapwork/watermask.npy", wm)
print(f"agua dentro da moldura: {100*wm[inside].mean():.1f}% da area")
v = a.copy(); v[wm] = (v[wm] * 0.4 + np.array([0, 0, 255]) * 0.6).astype(int); v[~wm & inside] = (v[~wm & inside] * 0.6 + np.array([255, 200, 0]) * 0.4).astype(int)
Image.fromarray(v.astype(np.uint8)).resize((468, 525)).save("mapwork/water_check.png")
# a tinta da caneta e o halo dela (8 px) contam como terra: estao sobre o Monte Diablo
ink_d = ink.copy()
for _ in range(8):
    ink_d = ink_d | np.roll(ink_d, 1, 0) | np.roll(ink_d, -1, 0) | np.roll(ink_d, 1, 1) | np.roll(ink_d, -1, 1)
wm &= ~ink_d
np.save("mapwork/watermask.npy", wm)
print(f"depois de tirar o halo da tinta: agua {100*wm[inside].mean():.1f}% da area")
v = a.copy(); v[wm] = (v[wm] * 0.4 + np.array([0, 0, 255]) * 0.6).astype(int)
Image.fromarray(v[150:500, 550:880].astype(np.uint8)).save("mapwork/water_check_diablo.png")
