"""Passo 2 do modelo conjunto: estimar o comportamento do cifrador no Z408 e no Z340 (texto e chave conhecidos).

Modelo (o mesmo do z32joint): para cada letra, homofonos numa ordem circular; o proximo simbolo da letra e
  o mesmo de antes com prob. s ("preguica"), o sucessor no circulo com prob. (1-s)*c, ou um sorteio com prob. (1-s)*(1-c).
Erro e = fracao de posicoes cujo simbolo pertence, na chave, a outra letra.
A ordem circular de cada letra e a que mais explica as transicoes (enumeracao exata, h <= 7).
Saida: posterior (prior uniforme) sobre a grade (c, s) -> joint/enc_prior_{mix,408,340}.txt
Z340 na ORDEM ESCRITA (ele cifrou depois de transpor; o rodizio aparece na ordem escrita, nao na de leitura).
"""
import os, json, itertools, math
from collections import defaultdict
import numpy as np

d = os.environ.get("ZWX", "external/winchxyz/")  # pasta com z408.json e z340.json (ver data/external/README.md)
z408, z340 = json.load(open(d + "z408.json")), json.load(open(d + "z340.json"))
C408, P408 = z408["ascii"], z408["plaintext"]
ro = z340["read_order"]
P340w = [""] * 340
for k, i in enumerate(ro):
    P340w[i] = z340["plaintext"][k]
C340w, P340w = z340["ascii"], "".join(P340w)

CS = np.round(np.arange(0.0, 1.0001, 0.05), 2)
SS = np.round(np.arange(0.0, 0.951, 0.05), 2)


def fit(C, P, key, name):
    sym2let = {s: L for L, hs in key.items() for s in hs}
    err = sum(1 for c, p in zip(C, P) if sym2let.get(c, p) != p)
    seqs = defaultdict(list)
    for c, p in zip(C, P):
        if sym2let.get(c) == p:
            seqs[p].append(c)
    stats = []
    for L, s in seqs.items():
        hs = sorted(set(key[L]))
        h = len(hs)
        if h < 2 or len(s) < 2:
            continue
        N = defaultdict(int)
        for a, b in zip(s, s[1:]):
            N[a, b] += 1
        best, bsig = -1, None
        for perm in itertools.permutations(hs[1:]):
            cyc = (hs[0],) + perm
            sig = {cyc[i]: cyc[(i + 1) % h] for i in range(h)}
            sc = sum(N[a, sig[a]] for a in hs)
            if sc > best:
                best, bsig = sc, sig
        same = sum(N[a, a] for a in hs)
        nxt = sum(N[a, bsig[a]] for a in hs)
        tot = sum(N.values())
        stats.append((h, tot, same, nxt))
    LL = np.zeros((len(CS), len(SS)))
    for ci, c in enumerate(CS):
        for si, sv in enumerate(SS):
            ll = 0.0
            for h, tot, same, nxt in stats:
                other = tot - same - nxt
                pu = (1 - sv) * (1 - c) / h
                ps = sv + pu
                pn = (1 - sv) * c + pu
                ll += same * math.log(max(ps, 1e-300)) + nxt * math.log(max(pn, 1e-300)) + other * math.log(max(pu, 1e-300))
            LL[ci, si] = ll
    post = np.exp(LL - LL.max()); post /= post.sum()
    pc, ps_ = post.sum(1), post.sum(0)
    mean_c, mean_s = (pc * CS).sum(), (ps_ * SS).sum()
    sd_c = math.sqrt((pc * (CS - mean_c) ** 2).sum()); sd_s = math.sqrt((ps_ * (SS - mean_s) ** 2).sum())
    T = sum(t for _, t, _, _ in stats); S = sum(x for _, _, x, _ in stats); X = sum(x for _, _, _, x in stats)
    print(f"{name}: erro e = {err}/{len(C)} = {err / len(C):.3f}; transicoes (letras com >=2 homofonos) {T}: "
          f"mesmo simbolo {S} ({S / T:.1%}), sucessor {X} ({X / T:.1%})")
    print(f"   posterior: c = {mean_c:.2f} +- {sd_c:.2f}, s = {mean_s:.2f} +- {sd_s:.2f}")
    return post, err / len(C)


p408, e408 = fit(C408, P408, z408["key_homophones"], "Z408 (ordem escrita)")
p340, e340 = fit(C340w, P340w, z340["key_homophones"], "Z340 (ordem escrita)")
p340r, _ = fit("".join(z340["ascii"][i] for i in ro), z340["plaintext"], z340["key_homophones"], "Z340 (ordem de leitura, so referencia)")
for tag, post in (("mix", 0.5 * p408 + 0.5 * p340), ("408", p408), ("340", p340)):
    with open(f"joint/enc_prior_{tag}.txt", "w") as f:
        for ci, c in enumerate(CS):
            for si, sv in enumerate(SS):
                if post[ci, si] > 1e-4:
                    f.write(f"{c} {sv} {post[ci, si]:.6f}" + chr(10))
    print(tag, "pontos (c, s) gravados:", sum(1 for _ in open(f"joint/enc_prior_{tag}.txt")))
