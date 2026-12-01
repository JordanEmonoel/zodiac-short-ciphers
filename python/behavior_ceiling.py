"""Teto de bits do "modelo do cifrador Zodiaco" para o padrao de repeticoes do Z32.

Modelo gerativo M (para cada letra L, com k_L homofonos):
  - k_L vem da chave do Z408 ou do Z340 (quantos simbolos ele deu a cada letra);
  - 1a ocorrencia: simbolo sorteado; depois, com prob. c segue o rodizio (proximo do ciclo),
    senao sorteia entre os k_L.  c=0 e o homofonico uniforme; c~0.95 e rodizio quase perfeito.
P_M(padrao | texto) = produto, letra a letra, da prob. de as ocorrencias formarem aquela particao
(quem repete simbolo com quem). Letras diferentes sempre tem simbolos diferentes.

Bits ganhos = KL(posterior || "toda frase consistente vale igual"), estimado com os trechos de ingles
que respeitam as 3 igualdades do Z32 (os mesmos rivais que o contador de solucoes contou):
  KL = sum_R (w_R/sum w) * log2(w_R / media(w)).   Nao pode passar de log2(N rivais) (saturacao).
Uso: python behavior_ceiling.py <pasta json> <pasta corpus>
"""
import itertools, json, math, re, sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import numpy as np

d, corpus = Path(sys.argv[1]), Path(sys.argv[2])
ALLOC = {}
for name in ("z408", "z340"):
    kh = json.load(open(d / f"{name}.json"))["key_homophones"]
    ALLOC[name] = {L: len(v) for L, v in kh.items()}
Z32 = "C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9"
REAL = [(0, 25), (1, 31), (5, 13)]


def canon(seq):
    m = {}
    return tuple(m.setdefault(x, len(m)) for x in seq)


@lru_cache(maxsize=None)
def part_table(k, m, c):
    """distribuicao das particoes (forma canonica) de m ocorrencias com k simbolos e rodizio c."""
    out = defaultdict(float)
    # cadeia de Markov nos rotulos: estado = rotulo atual
    def rec(seq, p):
        if len(seq) == m:
            out[canon(seq)] += p
            return
        last = seq[-1]
        for nx in range(k):
            q = (1 - c) / k + (c if nx == (last + 1) % k else 0.0)
            rec(seq + (nx,), p * q)
    for s in range(k):
        rec((s,), 1.0 / k)
    return dict(out)


def p_pattern(cipher, plain, alloc, c, kdefault=1):
    occ = defaultdict(list)
    seen = {}
    for s, L in zip(cipher, plain):
        if seen.setdefault(s, L) != L:
            return 0.0
        occ[L].append(s)
    p = 1.0
    for L, syms in occ.items():
        k = alloc.get(L, kdefault)
        m = len(syms)
        if m > 8:                       # raro em 32 letras; aproximacao: uniforme
            return float("nan")
        p *= part_table(k, m, c).get(canon(syms), 0.0)
        if p == 0.0:
            return 0.0
    return p


txt = "".join(re.sub("[^A-Z]", "", f.read_text(encoding="utf-8", errors="ignore").upper())
              for f in sorted(corpus.glob("*-0.txt")) + sorted(corpus.parent.glob("corpus2/*.txt")))
rivals = [txt[i:i + 32] for i in range(len(txt) - 32) if all(txt[i + a] == txt[i + b] for a, b in REAL)]
# consistente = mesma letra so onde o simbolo repete? Nao: homofonico permite mesma letra com simbolos diferentes.
print(f"rivais (ingles respeitando as 3 igualdades): {len(rivals):,}  -> saturacao em {math.log2(len(rivals)):.1f} bits")


def kl_bits(w):
    w = np.asarray(w, float)
    w = w[~np.isnan(w)]
    if w.sum() == 0:
        return float("inf"), 0
    pw = w / w.sum()
    nz = pw > 0
    return float((pw[nz] * np.log2(w[nz] / w.mean())).sum()), int(nz.sum())


print(f"\n{'alocacao':9s} {'rodizio c':>9s} {'bits ganhos':>11s} {'rivais com peso>0':>18s}")
res = {}
for an, alloc in ALLOC.items():
    for c in (0.0, 0.5, 0.75, 0.9, 0.99):
        w = [p_pattern(Z32, r, alloc, c) for r in rivals]
        b, nz = kl_bits(w)
        res[an, c] = b
        print(f"{an:9s} {c:9.2f} {b:11.2f} {nz:12,} de {len(rivals):,}")

# so a "abertura com simbolos novos": alocacao generosa (todo k = 7) -> mede o efeito sem o limite de homofonos
for c in (0.0, 0.9):
    w = [p_pattern(Z32, r, defaultdict(lambda: 7), c, kdefault=7) for r in rivals]
    print(f"{'todos k=7':9s} {c:9.2f} {kl_bits(w)[0]:11.2f}")

best = max(v for v in res.values() if v != float('inf'))
print(f"\nteto medido: {best:.1f} bits  (faltam ~86 bits; 10^26 rivais -> ~10^{26 - best * math.log10(2):.0f})")
