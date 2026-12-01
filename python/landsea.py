"""Filtro TERRA x MAR usando as cores do proprio mapa (o que o Zodiaco e o leitor viam).
Mascara de agua: mapwork/watermask.npy (python/map_measure/water.py: azul-acinzentado da agua, maioria 9x9,
tinta da caneta e seu halo contam como terra). Geometria e escala como em onpaper.py.
Etapas: gramatica -> dentro do papel -> em terra; e a cifra em cima de cada etapa.
Uso: python -I landsea.py joint/z32_meanings71
"""
import math, os, sys
import numpy as np
import types
# mesma geometria de onpaper.py (copiada para nao rodar o script dele)
op = types.SimpleNamespace(MI=float(os.environ.get("ZMI", 7.1)), PPM=17.71, NROT=4.88, DEC=16.9, CX=716.3, CY=321.8,
                           X0=7.5, X1=862.0, Y0=12.0, Y1=1046.0)
def _pix(d, k, inch, mode):
    deg = d * 30.0 if k == 1 else math.degrees(d)
    a = deg + op.DEC + (op.NROT if mode == "a" else 0.0)
    r = inch * op.MI * op.PPM
    return op.CX + r * math.sin(math.radians(a)), op.CY - r * math.cos(math.radians(a))
def _eff(ws):
    s = sum(ws)
    if s == 0:
        return 0
    return 2 ** -sum((w / s) * math.log2(w / s) for w in ws if w > 0)   # perplexidade, igual ao eff_n do Rust
op.pix, op.eff = _pix, _eff

WM = np.load(os.environ.get("ZWATER", "mapwork/watermask.npy"))
base = sys.argv[1]
for pn in ("uniforme", "quadrigramas", "qwen"):
    rows = []
    for l in open(f"{base}.{pn}.tsv", encoding="utf-8").read().splitlines()[1:]:
        d, k, i, po, pr = l.split("\t")
        if int(k) != 9:
            rows.append((float(d), int(k), float(i), float(po), float(pr)))
    print(f"\n=== peso de frase: {pn} (escala {op.MI} mi/pol) ===")
    for mode, nm in (("a", "norte verdadeiro + declinacao"), ("b", "topo do papel como norte + declinacao")):
        paper, land = [], []
        for r in rows:
            x, y = op.pix(r[0], r[1], r[2], mode)
            if op.X0 <= x <= op.X1 and op.Y0 <= y <= op.Y1:
                paper.append(r)
                if not WM[int(round(y)), int(round(x))]:
                    land.append((r, x, y))
        L = [t[0] for t in land]
        PR, PO = sum(r[4] for r in rows), sum(r[3] for r in rows)
        pp, pl = sum(r[4] for r in paper), sum(r[4] for r in L)
        qp, ql = sum(r[3] for r in paper), sum(r[3] for r in L)
        e = lambda S, j: op.eff([r[j] for r in S])
        print(f"[{nm}]")
        print(f"   tudo:           {len(rows):5d} significados; efetivos prior {e(rows,4):6.0f} -> com a cifra {e(rows,3):6.0f}")
        print(f"   no papel:       {len(paper):5d}; efetivos prior {e(paper,4):6.0f} -> com a cifra {e(paper,3):6.0f}")
        print(f"   no papel+terra: {len(L):5d}; efetivos prior {e(L,4):6.0f} -> com a cifra {e(L,3):6.0f}")
        print(f"   bits: papel {math.log2(e(rows,4)/e(paper,4)):.2f} + terra {math.log2(e(paper,4)/e(L,4)):.2f} + cifra {math.log2(e(L,4)/e(L,3)):.2f} "
              f"= {math.log2(e(rows,4)/e(L,3)):.2f}")
        print(f"   a cifra prefere terra? fracao em terra (dentro do papel): prior {100*pl/pp:.1f}% -> posterior {100*ql/qp:.1f}% (fator {ql/qp/(pl/pp):.2f})")
        for r, x, y in sorted(land, key=lambda t: -t[0][3])[:8]:
            ang = math.radians((r[0] * 30.0 if r[1] == 1 else math.degrees(r[0])) + op.DEC)
            mi = r[2] * op.MI
            la = 37.8816 + mi / 69.0 * math.cos(ang); lo = -121.9142 + mi / 69.0 * math.sin(ang) / math.cos(math.radians(37.8816))
            print(f"      {100*r[3]/ql:5.2f}% (prior {100*r[4]/pl:5.2f}%)  {r[0]:6.3f} {'h  ' if r[1]==1 else 'rad'} {r[2]:6.3f} pol ({mi:5.1f} mi) -> {la:.3f}, {lo:.3f}  [px {x:.0f},{y:.0f}]")
