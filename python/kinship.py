"""Teste de parentesco: o Z13 e o Z32 usam a mesma chave?

Estatisticas para um par (cifra de 13, cifra de 32):
  O = simbolos em comum
  S = pares ordenados de simbolos (a, b), a != b, que aparecem a distancia 1 ou 2 nas DUAS cifras
      (mesma chave + mesmo trecho de texto -> mesma sequencia de simbolos)
Calibracao com o proprio Zodiaco:
  mesma chave   : janela de 13 e janela de 32 (sem sobrepor) do MESMO texto (Z408, ou Z340 na ordem escrita)
  chave diferente: janela de 13 de um e janela de 32 do outro (Z408 x Z340: mesmo repertorio, chaves diferentes)
Fator de Bayes = P(estatistica >= observada | mesma chave) / P(... | chave diferente).
Tambem um nulo de permutacao: embaralhar a ordem dos simbolos dentro do Z13 e do Z32.
"""
import json, sys
from pathlib import Path
import numpy as np

d = Path(sys.argv[1])
j = {n: json.load(open(d / f"{n}.json")) for n in ("z408", "z340", "z13", "z32")}
Z408, Z340w, Z13, Z32 = j["z408"]["ascii"], j["z340"]["ascii"], j["z13"]["ascii"], j["z32"]["ascii"]


def pairs(s, gmax=2):
    return {(s[i], s[i + g]) for g in range(1, gmax + 1) for i in range(len(s) - g) if s[i] != s[i + g]}


def stats(a, b):
    return len(set(a) & set(b)), len(pairs(a) & pairs(b))


O, S = stats(Z13, Z32)
print(f"Z13 x Z32: simbolos em comum O={O}, pares vizinhos em comum S={S}: {sorted(pairs(Z13) & pairs(Z32))}")

rng = np.random.default_rng(5)


def sample(src13, src32, same, n=200000):
    out = np.empty((n, 2), int)
    for t in range(n):
        while True:
            i = rng.integers(0, len(src13) - 13 + 1)
            k = rng.integers(0, len(src32) - 32 + 1)
            if not same or k + 32 <= i or i + 13 <= k:
                break
        out[t] = stats(src13[i:i + 13], src32[k:k + 32])
    return out


same = np.vstack([sample(Z408, Z408, True, 100000), sample(Z340w, Z340w, True, 100000)])
diff = np.vstack([sample(Z408, Z340w, False, 100000), sample(Z340w, Z408, False, 100000)])


def tail(arr, o, s):
    return ((arr[:, 0] >= o) & (arr[:, 1] >= s)).mean()


print(f"\n{'':22s} {'media O':>8s} {'media S':>8s} {'P(O>=%d)' % O:>9s} {'P(S>=%d)' % S:>9s} {'P(ambos)':>9s}")
for name, arr in (("mesma chave", same), ("chave diferente", diff)):
    print(f"{name:22s} {arr[:, 0].mean():8.2f} {arr[:, 1].mean():8.2f} {(arr[:, 0] >= O).mean():9.4f} "
          f"{(arr[:, 1] >= S).mean():9.4f} {tail(arr, O, S):9.4f}")
for lab, f in (("S", lambda a: (a[:, 1] >= S).mean()), ("O e S", lambda a: tail(a, O, S))):
    ps, pd = f(same), f(diff)
    print(f"fator de Bayes (mesma/diferente) usando {lab}: {ps / pd if pd else float('inf'):.1f}  ({ps:.4f} / {pd:.4f})")

# nulo de permutacao: mesmos simbolos, ordem embaralhada (isola a parte "ordem" de S)
perm = []
for _ in range(100000):
    a = "".join(rng.permutation(list(Z13))); b = "".join(rng.permutation(list(Z32)))
    perm.append(len(pairs(a) & pairs(b)))
perm = np.array(perm)
print(f"\npermutacao (mesmos simbolos, ordem ao acaso): media S {perm.mean():.2f}, P(S>={S}) = {(perm >= S).mean():.4f}")

# simbolos exclusivos
s408, s340 = set(Z408), set(Z340w)
for n, c in (("Z13", Z13), ("Z32", Z32)):
    print(f"{n}: simbolos que nao existem no Z408 nem no Z340: {sorted(set(c) - s408 - s340)}")
