"""Teste inverso do Z32: lugares escolhidos ANTES (por motivos de fora da cifra) -> radianos e polegadas a partir
do Mt. Diablo -> frases da gramatica do z32_grammar.py -> quantas encaixam nas 3 repeticoes do Z32.
Nulo: os mesmos lugares girados para direcoes sorteadas (mesmas distancias, logo mesmas polegadas).

Lista pre-fixada (locais dos ataques do Zodiaco no mapa da Bay Area; coordenadas aproximadas, ~0,5 mi):
"""
import math
from collections import defaultdict
import numpy as np

src = open(__file__.replace("z32_places.py", "z32_grammar.py"), encoding="utf-8").read()
exec(src[:src.index("rows = list(")])          # so as definicoes da gramatica e gen()

PLACES = {
    "Lake Herman Road (dez/1968)": (38.094, -122.143),
    "Blue Rock Springs (jul/1969)": (38.130, -122.199),
    "Lake Berryessa (set/1969)": (38.581, -122.243),
    "Presidio Heights, Washington & Cherry (out/1969)": (37.7895, -122.4560),
    "Rodovia 132, sequestro de Kathleen Johns (mar/1970)": (37.640, -121.260),
}
OTHERS = {"Delegacia Ingleside (Grinell)": (37.7247, -122.4462)}
D0, DEC, MI = (37.8816, -121.9142), 16.9, 6.4

pairs = defaultdict(lambda: [0, 0])               # (rad, pol) -> [frases, encaixes]
REAL = [(0, 25), (1, 31), (5, 13)]
for t, rv, iv in dict.fromkeys(gen()):
    ok = all(t[a] == t[b] for a, b in REAL)
    p = pairs[round(rv, 4), round(iv, 4)]
    p[0] += 1; p[1] += ok
print(f"pares (rad, pol) na gramatica: {len(pairs):,}")


def polar(lat, lon):
    dy = (lat - D0[0]) * 69.0
    dx = (lon - D0[1]) * 69.0 * math.cos(math.radians(D0[0]))
    true_deg = math.degrees(math.atan2(dx, dy)) % 360
    return true_deg, math.hypot(dx, dy)


def roundings(v):
    return {round(round(v * q) / q, 4) for q in (1, 2, 4, 8, 10)}


def score(mag_deg, miles, cw=True):
    ang = mag_deg if cw else (360 - mag_deg) % 360
    r = math.radians(ang)
    n = f = 0
    for rv in roundings(r):
        rv = round(rv % round(2 * math.pi, 4), 4) if rv >= 2 * math.pi else rv
        for iv in roundings(miles / MI):
            a, b = pairs.get((rv, iv), (0, 0))
            n += a; f += b
    return n, f


rng = np.random.default_rng(3)
for cw in (True, False):
    print(f"\n=== radianos {'no sentido horario' if cw else 'no sentido anti-horario'} a partir do norte magnetico ===")
    real_f = real_n = hit = 0
    for name, (la, lo) in list(PLACES.items()) + list(OTHERS.items()):
        td, mi = polar(la, lo)
        mag = (td - DEC) % 360
        n, f = score(mag, mi, cw)
        rad = math.radians(mag if cw else 360 - mag)
        print(f"  {name:52s} {rad:5.2f} rad {mi / MI:5.2f} pol  frases {n:6,}  encaixam {f}")
        if name in PLACES:
            real_f += f; real_n += n; hit += f > 0
    null_f, null_hit = [], []
    dists = [polar(*p)[1] for p in PLACES.values()]
    for _ in range(5000):
        fs = [score(rng.uniform(0, 360), d, cw)[1] for d in dists]
        null_f.append(sum(fs)); null_hit.append(sum(x > 0 for x in fs))
    null_f, null_hit = np.array(null_f), np.array(null_hit)
    print(f"  ataques: {real_f} encaixes em {real_n:,} frases; {hit} de 5 lugares com >=1 encaixe")
    print(f"  girados ao acaso: encaixes media {null_f.mean():.1f} (p95 {np.percentile(null_f, 95):.0f}); "
          f"lugares com encaixe media {null_hit.mean():.1f}")
    print(f"  p-valor encaixes: {(null_f >= real_f).mean():.3f}   p-valor lugares: {(null_hit >= hit).mean():.3f}")
    crit = np.percentile(null_f, 95)
    print(f"  poder: se um dos 5 for o lugar certo (+1 encaixe), chance de dar p<0,05: {(null_f + 1 > crit).mean():.1%}")
