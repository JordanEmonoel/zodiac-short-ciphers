"""O Zodiaco reaproveitava a ligacao simbolo->letra entre cifras?

Compara as chaves do Z408 e do Z340 (mesma convencao ASCII de Oranchak, arquivos do repo winchxyz/zodiac-z13-z32).
Nulo: embaralha as letras da chave do Z340 entre os simbolos dela (mantem quantos homofonos cada letra tem).
Uso: python -I key_reuse.py <pasta com z408.json z340.json z32.json z13.json>
"""
import json, sys
from pathlib import Path
import numpy as np

d = Path(sys.argv[1])
k408 = json.load(open(d / "z408.json"))["key"]
k340 = json.load(open(d / "z340.json"))["key"]
z32 = json.load(open(d / "z32.json"))["ascii"]
z13 = json.load(open(d / "z13.json"))["ascii"] if (d / "z13.json").exists() else "AENz0K0M0[NAM"

shared = sorted(set(k408) & set(k340))
agree = [s for s in shared if k408[s] == k340[s]]
print(f"simbolos na chave do Z408: {len(k408)}, do Z340: {len(k340)}, em comum: {len(shared)}")
print(f"mesma letra nas duas chaves: {len(agree)} de {len(shared)}")
print("  " + "  ".join(f"{s}={k408[s]}" for s in agree))
print("  diferentes: " + "  ".join(f"{s}:{k408[s]}/{k340[s]}" for s in shared if s not in agree))

rng = np.random.default_rng(0)
syms = list(k340)
lets = np.array([k340[s] for s in syms])
idx = [syms.index(s) for s in shared]
a408 = np.array([k408[s] for s in shared])
R = 200000
null = np.empty(R, int)
for r in range(R):
    p = lets[rng.permutation(len(lets))]
    null[r] = (p[idx] == a408).sum()
print(f"\nacaso: media {null.mean():.2f}, p95 {np.percentile(null, 95):.0f}, p99 {np.percentile(null, 99):.0f}, max {null.max()}")
print(f"p-valor (acaso >= {len(agree)}): {(null >= len(agree)).mean():.5f}")

# o que isso diz para o Z32 e o Z13
for name, c in (("Z32", z32), ("Z13", z13)):
    print(f"\n{name}: {c}")
    for tag, k in (("chave Z408", k408), ("chave Z340", k340)):
        print(f"  {tag}: " + "".join(k.get(ch, ".") for ch in c) + f"   ({sum(ch in k for ch in c)}/{len(c)} simbolos cobertos)")
    both = "".join(k408[ch] if ch in agree else "." for ch in c)
    print(f"  so onde as duas chaves concordam: {both}")
