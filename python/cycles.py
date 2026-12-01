"""Ciclos de homofonos: o Zodiaco usava os simbolos de cada letra em rodizio?

1. Rigidez no Z408 e no Z340 (ordem em que ele cifrou): para cada letra, a sequencia de simbolos usados.
2. Regra para 32 letras: dentro da janela, para cada letra existe um periodo p (1 <= p <= kmax da letra)
   tal que duas ocorrencias usam o mesmo simbolo  <=>  a distancia entre elas (em ocorrencias) e multiplo de p.
   kmax(letra) = maior numero de homofonos daquela letra nas chaves do Z408 e do Z340.
   Sensibilidade: fracao das janelas de 32 letras do Z408/Z340 (texto verdadeiro) que passam.
3. Acaso: fracao de textos ingleses de 32 letras que encaixam nas repeticoes do Z32 e passam.
4. As 371 candidatas da gramatica de radianos.
Uso: python cycles.py <pasta json> <corpus.txt>
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

d, corpus = Path(sys.argv[1]), Path(sys.argv[2])
z408, z340 = json.load(open(d / "z408.json")), json.load(open(d / "z340.json"))
C408, P408 = z408["ascii"], z408["plaintext"]
C340 = "".join(z340["ascii"][i] for i in z340["read_order"]); P340 = z340["plaintext"]
Z32 = "C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9"

KMAX = defaultdict(lambda: 1)
for z in (z408, z340):
    for L, hs in z["key_homophones"].items():
        KMAX[L] = max(KMAX[L], len(hs))


# ---------- 1. rigidez do rodizio no texto inteiro ----------
def rigidity(C, P, name):
    seqs = defaultdict(list)
    for c, p in zip(C, P):
        seqs[p].append(c)
    nxt = tot = 0
    for L, s in seqs.items():
        hs = sorted(set(s))
        k = len(hs)
        if k < 2:
            continue
        # ordem de ciclo dominante: sucessor mais comum de cada simbolo
        succ = defaultdict(lambda: defaultdict(int))
        for a, b in zip(s, s[1:]):
            succ[a][b] += 1
        for a, b in zip(s, s[1:]):
            tot += 1
            nxt += b == max(succ[a], key=succ[a].get)
    same = sum(a == b for L, s in seqs.items() if len(set(s)) > 1 for a, b in zip(s, s[1:]))
    print(f"{name}: transicoes que seguem o sucessor dominante {nxt / tot:.1%}; "
          f"mesmo simbolo 2x seguidas (letra com >=2 homofonos): {same}/{tot}")


rigidity(C408, P408, "Z408")
rigidity(C340, P340, "Z340 (ordem de leitura)")


# ---------- 2. regra para uma janela ----------
def consistent(C, P, kmax=KMAX):
    occ = defaultdict(list)
    for c, p in zip(C, P):
        occ[p].append(c)
    sym_letter = {}
    for c, p in zip(C, P):          # um simbolo = uma letra (homofonica)
        if sym_letter.setdefault(c, p) != p:
            return False
    for L, s in occ.items():
        ok = False
        for p in range(1, kmax[L] + 1):
            if all((s[i] == s[j]) == ((j - i) % p == 0) for i in range(len(s)) for j in range(i + 1, len(s))):
                ok = True; break
        if not ok:
            return False
    return True


def windows(C, P, n=32):
    return [consistent(C[i:i + n], P[i:i + n]) for i in range(len(C) - n + 1)]


w408, w340 = windows(C408, P408), windows(C340, P340)
sens = (sum(w408) + sum(w340)) / (len(w408) + len(w340))
print(f"\njanelas de 32 do Z408 que passam: {np.mean(w408):.1%}; do Z340: {np.mean(w340):.1%}; juntas: {sens:.1%}")

# ---------- 3. acaso: ingles que encaixa nas repeticoes do Z32 ----------
REAL = [(0, 25), (1, 31), (5, 13)]
txt = "".join(re.sub("[^A-Z]", "", f.read_text(encoding="utf-8", errors="ignore").upper()) for f in sorted(corpus.glob("*-0.txt")) + sorted(corpus.parent.glob("corpus2/*.txt")))
fits = [txt[i:i + 32] for i in range(0, len(txt) - 32) if all(txt[i + a] == txt[i + b] for a, b in REAL)]
passed = [consistent(Z32, f) for f in fits]
q = np.mean(passed)
print(f"ingles ({len(txt):,} letras) que encaixa nas 3 repeticoes: {len(fits):,} trechos; passam no rodizio: {q:.1%}")
print(f"fator de Bayes de passar: {sens / q:.2f}x  (de reprovar: {(1 - sens) / (1 - q):.2f}x)")

# ---------- 4. candidatas da gramatica de radianos ----------
src = (Path(__file__).parent / "z32_grammar.py").read_text(encoding="utf-8")
ns = {}
exec(src[:src.index("rows = list(")], ns)
cands = sorted({t for t, rv, iv in ns["gen"]() if all(t[a] == t[b] for a, b in REAL)})
ok = [t for t in cands if consistent(Z32, t)]
print(f"\ncandidatas de radianos: {len(cands)}; passam no rodizio: {len(ok)} (esperado por acaso {len(cands) * q:.0f})")
for t in ok[:40]:
    print("   ", t)
