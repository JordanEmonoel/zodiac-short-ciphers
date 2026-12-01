"""Filtro 'cai dentro do papel' com a geometria MEDIDA do recorte (map_measure_out.txt):
- imagem do recorte: moldura x 7.5..862, y 12..1046 px; pico do Monte Diablo em (716.3, 321.8) px;
- 17.71 px por milha real; norte verdadeiro girado +4.88 graus (horario) em relacao ao topo do papel;
- escala do papel: ZMI mi/pol (padrao 7.1).
Para cada significado (direcao, polegadas) calcula onde cai NA IMAGEM e se fica dentro da moldura.
Dois jeitos de girar: (a) rumo verdadeiro = direcao + declinacao 16.9 (como no modelo);
                      (b) o leitor toma o topo do papel como norte: rumo no papel = direcao + 16.9.
Relata: fracao do prior e do posterior (cifra) dentro do papel; significados efetivos so no papel; melhores no papel.
Uso: python -I onpaper.py joint/z32_meanings71
"""
import math, os, sys

MI = float(os.environ.get("ZMI", 7.1))
PPM, NROT, DEC = 17.71, 4.88, 16.9
CX, CY = 716.3, 321.8
X0, X1, Y0, Y1 = 7.5, 862.0, 12.0, 1046.0


def pix(d, k, inch, mode):
    deg = d * 30.0 if k == 1 else math.degrees(d)
    a = deg + DEC + (NROT if mode == "a" else 0.0)     # angulo horario a partir do topo do papel
    r = inch * MI * PPM
    return CX + r * math.sin(math.radians(a)), CY - r * math.cos(math.radians(a))


def eff(ws):
    s = sum(ws)
    if s == 0:
        return 0
    return 2 ** -sum((w / s) * math.log2(w / s) for w in ws if w > 0)   # perplexidade, igual ao eff_n do Rust


base = sys.argv[1]
for pn in ("uniforme", "quadrigramas", "qwen"):
    rows = []
    for l in open(f"{base}.{pn}.tsv", encoding="utf-8").read().splitlines()[1:]:
        d, k, i, po, pr = l.split("\t")
        rows.append((float(d), int(k), float(i), float(po), float(pr)))
    print(f"\n=== peso de frase: {pn} (escala {MI} mi/pol) ===")
    for mode, nm in (("a", "norte verdadeiro + declinacao"), ("b", "topo do papel como norte + declinacao")):
        inside = []
        for r in rows:
            if r[1] == 9:
                continue
            x, y = pix(r[0], r[1], r[2], mode)
            if X0 <= x <= X1 and Y0 <= y <= Y1:
                inside.append(r)
        PR = sum(r[4] for r in rows if r[1] != 9); PO = sum(r[3] for r in rows if r[1] != 9)
        pr_in = sum(r[4] for r in inside); po_in = sum(r[3] for r in inside)
        print(f"[{nm}] dentro do papel: {len(inside)} de {sum(1 for r in rows if r[1] != 9)} significados; "
              f"prior {100*pr_in/PR:.1f}% -> posterior {100*po_in/PO:.1f}% (fator da cifra para 'dentro do papel' {po_in/PO/(pr_in/PR):.2f})")
        if pr_in == 0:
            continue
        e0, e1 = eff([r[4] for r in inside]), eff([r[3] for r in inside])
        print(f"   so no papel: efetivos prior {e0:.0f} -> posterior {e1:.0f} ({math.log2(e0/e1):.2f} bits); "
              f"o filtro sozinho corta {math.log2(eff([r[4] for r in rows if r[1] != 9]) / e0):.2f} bits de significados")
        top = sorted(inside, key=lambda r: -r[3])[:6]
        for r in top:
            x, y = pix(r[0], r[1], r[2], mode)
            # volta para lat/lon (norte verdadeiro)
            ang = math.radians((r[0] * 30.0 if r[1] == 1 else math.degrees(r[0])) + DEC)
            mi = r[2] * MI
            la = 37.8816 + mi / 69.0 * math.cos(ang); lo = -121.9142 + mi / 69.0 * math.sin(ang) / math.cos(math.radians(37.8816))
            print(f"      {100*r[3]/po_in:5.2f}% (prior {100*r[4]/pr_in:5.2f}%)  {r[0]:6.3f} {'h  ' if r[1]==1 else 'rad'} {r[2]:6.3f} pol ({mi:5.1f} mi) -> {la:.3f}, {lo:.3f}")
