import sys, numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
blue = (b - r > 60) & (b - g > 30)
ys, xs = np.nonzero(blue)
print("pixels azuis", len(xs), "bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max())
# mapa ASCII da regiao da cruz (1 char = 2 px)
x0, x1, y0, y1 = 640, 820, 200, 440
for y in range(y0, y1, 3):
    print("".join("#" if blue[y:y+3, x:x+2].any() else "." for x in range(x0, x1, 2)))
np.save("mapwork/blue.npy", blue)
