"""Lista de moradores de San Francisco (Polk 1974, OCR do Internet Archive) contra o Z13.

Extrai pares (nome, inicial do meio, sobrenome) de homens, testa as formas de 12/13/14 letras
nos mesmos modelos de erro do z13_errors2.py e compara com o esperado por acaso.
So imprime contagens agregadas: um encaixe nao e evidencia contra ninguem.

Uso: python -I sf_names.py <sf1974.txt> <pasta_nomes>
"""
import csv, re, sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import numpy as np
from z13_errors2 import MODELS, enc
import z13_analysis as za

src, names_dir = Path(sys.argv[1]), Path(sys.argv[2])

ABBR = {"ROBT": "ROBERT", "WM": "WILLIAM", "JAS": "JAMES", "CHAS": "CHARLES", "RICHD": "RICHARD",
        "THOS": "THOMAS", "GEO": "GEORGE", "JOS": "JOSEPH", "SAML": "SAMUEL", "EDW": "EDWARD",
        "EDWD": "EDWARD", "DANL": "DANIEL", "BENJ": "BENJAMIN", "FREDK": "FREDERICK", "JNO": "JOHN",
        "ALEX": "ALEXANDER", "ANDW": "ANDREW", "ARCHD": "ARCHIBALD", "BERND": "BERNARD",
        "GILBT": "GILBERT", "HY": "HENRY", "LAWR": "LAWRENCE", "MICHL": "MICHAEL", "NATHL": "NATHANIEL",
        "NICHS": "NICHOLAS", "PATK": "PATRICK", "THEO": "THEODORE", "WALT": "WALTER", "WILFD": "WILFRED",
        "CHRIS": "CHRISTOPHER", "DOUG": "DOUGLAS", "STEPH": "STEPHEN", "ALBT": "ALBERT",
        "HERBT": "HERBERT", "LEOND": "LEONARD", "RAYMD": "RAYMOND", "EDMD": "EDMUND"}

# sexo dos nomes: nascidos 1895-1955 (adultos em 1974)
boy, girl = Counter(), Counter()
with open(names_dir / "babynames.csv", newline="") as f:
    for r in csv.DictReader(f):
        if 1895 <= int(r["year"]) <= 1955:
            (boy if r["sex"] == "boy" else girl)[r["name"].upper()] += float(r["percent"])
MALE = {n for n in boy if boy[n] > 2 * girl.get(n, 0) and boy[n] > 1e-4} | set(ABBR)
SURN = set()
with open(names_dir / "surnames.csv", newline="") as f:
    for r in csv.DictReader(f):
        SURN.add(r["name"].upper())

TOK = re.compile(r"[A-Za-z]+")
JUNK = re.compile(r"^[\s\"'■•.,:;!|*^~`«»-]*")

people = set()          # (nome, inicial, sobrenome)
cur, cur_age = None, 99
heads = dittos = lines = 0
for line in src.open(encoding="utf-8", errors="ignore"):
    cur_age += 1
    raw = line.rstrip("\n")
    if not raw.strip():
        continue
    lines += 1
    lead_junk = JUNK.match(raw).group(0).strip()
    t = TOK.findall(raw)
    if len(t) < 2:
        continue
    a, b = t[0].upper(), t[1].upper()
    mid = t[2].upper() if len(t) > 2 and len(t[2]) == 1 else ""
    # linha de sobrenome: "Sobrenome  Nome ..." (sobrenome com maiuscula, conhecido, >2 letras)
    if not lead_junk and t[0][0].isupper() and t[0][1:].islower() and len(a) > 2 and a in SURN \
            and b in MALE and raw.lstrip().startswith(t[0]):
        cur, cur_age = a, 0
        people.add((ABBR.get(b, b), mid, a)); heads += 1
        continue
    if t[0][0].isupper() and len(a) > 2 and a in SURN and a not in MALE and not lead_junk:
        cur, cur_age = a, 0          # sobrenome novo sem nome masculino na mesma linha
        continue
    # linha "ditto": comeca com o nome dado, sob o ultimo sobrenome (dentro de 60 linhas)
    if cur and cur_age < 60 and a in MALE and t[0][0].isupper() and t[0][1:].islower() \
            and raw.lstrip(" \"'■•.,:;!|*-").startswith(t[0]):
        mid = t[1].upper() if len(t[1]) == 1 else ""
        people.add((ABBR.get(a, a), mid, cur)); dittos += 1
        cur_age = 0

print(f"linhas nao vazias: {lines:,}  pares lidos: {heads + dittos:,} ({heads:,} em linha de sobrenome, {dittos:,} repetidos)")
print(f"homens distintos (nome, inicial, sobrenome): {len(people):,}")
print(f"sobrenomes distintos: {len({p[2] for p in people}):,}   nomes distintos: {len({p[0] for p in people}):,}")


def forms(p):
    fn, mi, ln = p
    out = {("nome+sobrenome", fn + ln)}
    if mi:
        out.add(("nome+inicial+sobrenome", fn + mi + ln))
    for nk in za.NICK.get(fn, []):
        out.add(("apelido+sobrenome", nk + ln))
    out.add(("sobrenome+nome", ln + fn))
    return out


def tabulate(pp):
    bf = defaultdict(set)
    for p in pp:
        for kind, s in forms(p):
            bf[kind].add(s)
    out = {}
    for kind, ss in bf.items():
        for m, (n, fit) in MODELS.items():
            cand = sorted(s for s in ss if len(s) == n)
            out[kind, m] = (len(cand), int(fit(enc(cand)).sum()) if cand else 0)
    return out


real = tabulate(people)
plist = sorted(people)
rng = np.random.default_rng(1)
R = 20
null = defaultdict(list)
for _ in range(R):  # nulo: recombina nomes (com inicial) e sobrenomes da propria lista
    perm = rng.permutation(len(plist))
    fake = {(plist[i][0], plist[i][1], plist[j][2]) for i, j in enumerate(perm)}
    for key, (_, k) in tabulate(fake).items():
        null[key].append(k)

print()
print(f"{'forma':24s} {'modelo':22s} {'testadas':>9s} {'encaixam':>9s} {'acaso (media, faixa)':>22s}")
for (kind, m), (nc, k) in sorted(real.items()):
    v = null[kind, m]
    print(f"{kind:24s} {m:22s} {nc:9,} {k:9,} {np.mean(v):10.1f} ({min(v)}-{max(v)})")
