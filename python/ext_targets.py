"""Alvos EXTERNOS contra o modelo conjunto calibrado (juntar o canal da cifra com o canal geografico).
Os alvos vieram de outras pessoas, antes de qualquer conta nossa, por isso a cifra os testa de forma limpa:
  T1 (primario): significado exato 4 radianos, 5 polegadas (leitura do site Zodiac Ciphers, 2020: cai em San Francisco).
  T2: todos os significados cujo ponto cai a <= 1 mi e <= 3 mi da delegacia de Ingleside (37.7247, -122.4463),
      o local apontado por essa mesma leitura.
  T3: todos os significados cujo ponto cai dentro de San Francisco (caixa 37.70-37.81 N, 122.52-122.36 W).
Estatistica: fator de Bayes da cifra = posterior/prior do conjunto de significados (peso de frase uniforme = primario).
Nulos: T1 -> fracao (ponderada pelo prior) dos significados com fator >= o observado;
       T2/T3 -> mesma regiao girada em volta do Monte Diablo (360 giros de 1 grau), fator em cada giro.
Aviso: eu ja tinha visto a lista dos 10 melhores (que inclui 4,0 rad / 5,2 pol) antes de escrever isto.
Uso: python -I ext_targets.py joint/z32_meanings
"""
import math, sys

D0 = (37.8816, -121.9142)
import os
DEC, MI = float(os.environ.get("ZDEC", 16.9)), float(os.environ.get("ZMI", 6.4))  # ZMI=7.02: escala real do papel (medida 01/12)
ING = (37.7247, -122.4463)


def where(d, k, i):
    deg = d * 30.0 if k == 1 else math.degrees(d)
    b = math.radians(deg + DEC)
    r = i * MI / 69.0
    return D0[0] + r * math.cos(b), D0[1] + r * math.sin(b) / math.cos(math.radians(D0[0]))


def miles(a, b):
    dy = (a[0] - b[0]) * 69.0
    dx = (a[1] - b[1]) * 69.0 * math.cos(math.radians(D0[0]))
    return math.hypot(dx, dy)


def rot(p, ang):
    """gira o ponto p em volta do Monte Diablo (em coordenadas locais em milhas)."""
    c = math.cos(math.radians(D0[0]))
    x, y = (p[1] - D0[1]) * 69 * c, (p[0] - D0[0]) * 69
    a = math.radians(ang)
    x2, y2 = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    return D0[0] + y2 / 69, D0[1] + x2 / (69 * c)


base = sys.argv[1]
for pn in ("uniforme", "quadrigramas", "qwen"):
    rows = []
    for l in open(f"{base}.{pn}.tsv", encoding="utf-8").read().splitlines()[1:]:
        d, k, i, po, pr = l.split("\t")
        d, k, i, po, pr = float(d), int(k), float(i), float(po), float(pr)
        pt = where(d, k, i) if k != 9 else None
        rows.append((d, k, i, po, pr, pt))
    print(f"\n=== peso de frase: {pn} ===")
    # T1
    t1 = [r for r in rows if r[1] == 0 and abs(r[0] - 4) < 1e-9 and abs(r[2] - 5) < 1e-9]
    if not t1 or t1[0][4] == 0:
        print("T1 4 rad / 5 pol: nenhuma frase da gramatica com esse sentido encaixa no Z32")
    else:
        po, pr = t1[0][3], t1[0][4]
        bf = po / pr
        tail = sum(r[4] for r in rows if r[4] > 0 and r[3] / r[4] >= bf) / sum(r[4] for r in rows)
        print(f"T1 4 rad / 5 pol: prior {100*pr:.4f}% -> posterior {100*po:.4f}%; fator de Bayes {bf:.2f} "
              f"({math.log2(bf):+.2f} bits); fracao do prior com fator >= isso: {tail:.3f}; ponto {where(4,0,5)[0]:.3f}, {where(4,0,5)[1]:.3f} "
              f"({miles(where(4,0,5), ING):.1f} mi de Ingleside)")

    def region_bf(test):
        po = sum(r[3] for r in rows if r[5] and test(r[5]))
        pr = sum(r[4] for r in rows if r[5] and test(r[5]))
        return (po / pr if pr > 0 else None), pr

    regs = [
        ("T2 <=1 mi de Ingleside", lambda ang: (lambda p: miles(p, rot(ING, ang)) <= 1)),
        ("T2 <=3 mi de Ingleside", lambda ang: (lambda p: miles(p, rot(ING, ang)) <= 3)),
        ("T3 dentro de SF", lambda ang: (lambda p: 37.70 <= rot(p, -ang)[0] <= 37.81 and -122.52 <= rot(p, -ang)[1] <= -122.36)),
    ]
    for name, mk in regs:
        bf, pr = region_bf(mk(0))
        if bf is None:
            print(f"{name}: nenhum significado cai ali"); continue
        null = [b for b, p in (region_bf(mk(a)) for a in range(1, 360)) if b is not None]
        pct = (1 + sum(b >= bf for b in null)) / (1 + len(null))
        print(f"{name}: prior {100*pr:.3f}%; fator de Bayes {bf:.2f} ({math.log2(bf):+.2f} bits); "
              f"giros com fator >= : p = {pct:.3f} ({len(null)} giros validos)")
