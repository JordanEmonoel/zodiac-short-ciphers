"""Z32 + mapa: todas as frases "N radianos e M polegadas" de 32 letras contra as repeticoes do Z32.

Gramatica fixada ANTES de olhar os encaixes (prefixo + numero + unidade + ligacao + numero + unidade + sufixo).
Teste-chave: o padrao real do Z32 (0=25, 1=31, 5=13) e encaixado por MAIS frases da gramatica do que
padroes aleatorios de 3 pares? Se a pista dos radianos descreve o texto, deveria ser.
"""
import math
from collections import Counter, defaultdict
import numpy as np

UN = ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN", "ELEVEN", "TWELVE",
      "THIRTEEN", "FOURTEEN", "FIFTEEN", "SIXTEEN", "SEVENTEEN", "EIGHTEEN", "NINETEEN", "TWENTY"]
FR = [("", 0)]
FR += [(s, 0.5) for s in ("ANDAHALF", "ANDONEHALF")]
FR += [(s, 0.25) for s in ("ANDAQUARTER", "ANDONEQUARTER")] + [("ANDTHREEQUARTERS", 0.75)]
FR += [(f"POINT{UN[d]}", d / 10) for d in range(1, 10)]
FR += [("ANDANEIGHTH", .125), ("ANDONEEIGHTH", .125)] + [(f"AND{UN[k]}EIGHTHS", k / 8) for k in (3, 5, 7)]


def numbers(maxn):
    out = [("AHALF", .5), ("ONEHALF", .5), ("HALF", .5)]
    for n in range(maxn + 1):
        for s, v in FR:
            if n == 0 and s:
                continue
            out.append((UN[n] + s, n + v))
    return out


RAD = [(s, v) for s, v in numbers(6) if v < 2 * math.pi]
INC = [(s, v) for s, v in numbers(20) if 0 < v <= 20]
RU, IU = ["RADIANS", "RADIAN"], ["INCHES", "INCH"]
PRE = ["", "THE", "BOMB", "THEBOMB", "THEBOMBIS", "BOMBIS", "ITIS", "IT", "IS", "AT", "GO", "DIG", "DIGAT", "SET",
       "SETAT", "FIND", "FINDIT", "LOOK", "LOOKAT", "FROMDIABLO", "FROMMTDIABLO", "FROMMOUNTDIABLO", "MTDIABLO",
       "DIABLO", "ITSAT", "ITISAT", "BURIEDAT", "BURIED", "PLANTED", "HIDDEN", "HIDDENAT", "LOCATEDAT", "GOTO",
       "GOOUT", "WALK", "MEASURE", "COUNT", "GOALONG", "BOMBAT", "THEBOMBAT", "ITSBURIED", "ITSBURIEDAT"]
JOIN = ["", "AND", "THEN", "PLUS", "AT", "BY", "ALONG"]
SUF = ["", "ALONG", "OUT", "OUTWARD", "AWAY", "FROMDIABLO", "FROMMTDIABLO", "FROMCENTER", "FROMTHECENTER", "FROMZERO",
       "ALONGRADIAN", "ALONGTHERADIAN", "ALONGTHERADIANS", "ONTHEMAP", "ONMAP", "DIGTHERE", "DIGHERE", "THERE", "HERE",
       "OUTWARDS", "ALONGIT", "ALONGTHATLINE", "ALONGTHELINE", "FROMTHEPEAK", "FROMTHETOP", "FROMMTN"]
MID2 = ["", "ALONG", "ON", "AT", "OUT", "ALONGTHE", "OUTALONG", "OUTON", "BY", "AND"]  # "M polegadas <mid> N radianos"


def gen():
    rad_by_len = defaultdict(list)
    for s, v in RAD:
        for u in RU:
            rad_by_len[len(s + u)].append((s + u, v))
    inc_by_len = defaultdict(list)
    for s, v in INC:
        for u in IU:
            inc_by_len[len(s + u)].append((s + u, v))
    for p in PRE:
        for x in SUF:
            for order, mids in (("RI", JOIN), ("IR", MID2)):
                for j in mids:
                    rest = 32 - len(p) - len(x) - len(j)
                    for lr, rl in rad_by_len.items():
                        il = inc_by_len.get(rest - lr)
                        if not il:
                            continue
                        for rs, rv in rl:
                            for is_, iv in il:
                                core = rs + j + is_ if order == "RI" else is_ + j + rs
                                yield p + core + x, rv, iv


rows = list(dict.fromkeys(gen()))   # sem duplicatas exatas
txt = sorted({r[0] for r in rows})
M = np.frombuffer("".join(txt).encode(), np.uint8).reshape(len(txt), 32)
print(f"frases distintas de 32 letras: {len(txt):,}   pares (radianos, polegadas) distintos: {len({(r[1], r[2]) for r in rows}):,}")

REAL = [(0, 25), (1, 31), (5, 13)]


def nfit(pairs):
    ok = np.ones(len(M), bool)
    for a, b in pairs:
        ok &= M[:, a] == M[:, b]
    return ok


fit = nfit(REAL)
print(f"encaixam no padrao real do Z32: {fit.sum():,}  (1 em {len(txt) / max(fit.sum(), 1):,.0f})")

# nulo: 2000 padroes aleatorios de 3 pares disjuntos em 32 posicoes
rng = np.random.default_rng(7)
null = []
for _ in range(2000):
    p = rng.permutation(32)[:6]
    null.append(int(nfit([(p[0], p[1]), (p[2], p[3]), (p[4], p[5])]).sum()))
null = np.array(null)
print(f"padroes aleatorios: mediana {np.median(null):.0f}, p90 {np.percentile(null, 90):.0f}, max {null.max()}")
print(f"fracao de padroes aleatorios com >= encaixes que o real: {(null >= fit.sum()).mean():.3f}")

# o que os encaixes dizem sobre o lugar
fs = set(np.array(txt)[fit])
hits = Counter((rv, iv) for t, rv, iv in rows if t in fs)
allp = {(r[1], r[2]) for r in rows}
print(f"\npares (rad, pol) com pelo menos 1 frase que encaixa: {len(hits):,} de {len(allp):,} ({len(hits) / len(allp):.1%})")
D0, DEC, MI = (37.8816, -121.9142), 16.9, 6.4


def where(r, i):
    brg = math.radians(math.degrees(r) + DEC)    # radianos no sentido horario a partir do N magnetico
    d = i * MI / 69.0
    return D0[0] + d * math.cos(brg), D0[1] + d * math.sin(brg) / math.cos(math.radians(D0[0]))


print("pares com mais frases que encaixam (rad, pol -> lat, lon):")
for (r, i), c in hits.most_common(15):
    la, lo = where(r, i)
    ex = next(t for t, rv, iv in rows if t in fs and rv == r and iv == i)
    print(f"  {c:4d}  {r:5.3f} rad  {i:5.2f} pol ({i * MI:5.1f} mi) -> {la:.3f}, {lo:.3f}   ex: {ex}")
for tag, (r, i) in (("Grinell 4 rad 5 pol", (4, 5)),):
    print(f"\n{tag}: frases geradas {sum(1 for t, rv, iv in rows if rv == r and iv == i):,}, encaixam {hits.get((r, i), 0)}")
