"""Z13 com erros de cifragem: quantas frases/nomes encaixam se 1 ou 2 simbolos estiverem errados?

Modelo de erro: o assassino escreveu o simbolo errado em k posicoes. A letra verdadeira dessas
posicoes fica livre. O minimo de erros que um texto precisa e exato e simples:
    erros(s) = soma sobre os grupos de igualdade de (tamanho do grupo - maior n de letras iguais)
(trocar um simbolo por outro que ja existe tambem cai aqui: a posicao "errada" fica livre).

Uso: python z13_errors.py <pasta_nomes> [--lm]
"""
import csv, sys
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import numpy as np

import os
Z13 = os.environ.get("ZPAT", "AENz0K0M0[NAM")  # leitura alternativa opcional (13 simbolos)
G = defaultdict(list)
for i, c in enumerate(Z13):
    G[c].append(i)
GROUPS = [g for g in G.values() if len(g) > 1]  # {0,11} {1,10} {7,12} {4,6,8}
POP = 60e6
HERE = Path(__file__).parent


def errors_str(s):
    return sum(len(g) - max(sum(s[i] == s[j] for j in g) for i in g) for g in GROUPS)


def errors_mat(M):
    """M: (N,13) uint8 -> minimo de erros por linha."""
    e = np.zeros(len(M), dtype=np.int8)
    for g in GROUPS:
        if len(g) == 2:
            e += M[:, g[0]] != M[:, g[1]]
        else:
            a, b, c = (M[:, i] for i in g)
            n_eq_pairs = (a == b).astype(np.int8) + (a == c) + (b == c)
            e += np.where(n_eq_pairs == 3, 0, np.where(n_eq_pairs >= 1, 1, 2)).astype(np.int8)
    return e


def enc(words):
    return np.frombuffer("".join(words).encode(), dtype=np.uint8).reshape(len(words), -1)


def load_names(d):
    first = defaultdict(float)
    with open(Path(d, "babynames.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if r["sex"] == "boy" and 1920 <= int(r["year"]) <= 1950:
                first[r["name"].upper()] += float(r["percent"])
    fp = sum(first.values())
    first = {k: v / fp for k, v in first.items() if k.isalpha()}
    last = {}
    with open(Path(d, "surnames.csv"), newline="") as f:
        for r in csv.DictReader(f):
            n = r["name"].upper()
            if n.isalpha():
                last[n] = float(r["prop100k"]) / 1e5
    lp = sum(last.values())
    return first, {k: v / lp for k, v in last.items()}


def pair_scan(heads, tails, kmax=2, keep=8):
    """heads/tails: dict palavra->peso. Retorna massa com 13 letras, massa por n de erros, exemplos."""
    tl = defaultdict(list)
    for t, w in tails.items():
        tl[len(t)].append((t, w))
    tl = {L: (enc([t for t, _ in v]), np.array([w for _, w in v]), [t for t, _ in v]) for L, v in tl.items()}
    p13 = 0.0
    mass = np.zeros(kmax + 1)
    ex = [[] for _ in range(kmax + 1)]
    for h, hw in heads.items():
        L = 13 - len(h)
        if L not in tl:
            continue
        T, W, names = tl[L]
        M = np.concatenate([np.tile(np.frombuffer(h.encode(), np.uint8), (len(T), 1)), T], 1)
        e = errors_mat(M)
        p13 += hw * W.sum()
        for k in range(kmax + 1):
            sel = np.nonzero(e == k)[0]
            if len(sel):
                mass[k] += hw * W[sel].sum()
                best = sel[np.argsort(-W[sel])[:keep]]
                ex[k] += [(hw * W[i], f"{h} {names[i]}") for i in best]
    return p13, mass, [sorted(x, reverse=True)[:keep] for x in ex]


def report(title, p13, mass):
    print(f"\n--- {title}: {p13:.1%} dos homens tem 13 letras nessa forma ---")
    cum = 0.0
    for k, m in enumerate(mass):
        cum += m
        print(f"   ate {k} erro(s): 1 em {p13 / cum:>14,.0f} dos de 13 letras  ->  ~{cum * POP:>10,.0f} homens")



def load_people():
    """Lista de suspeitos: NAO vem no repositorio publico. Aponte ZSUSPECTS para um arquivo no formato
    do z13suspects (linhas 'P: nome', 'F: primeiros nomes', 'M: nomes do meio', 'L: sobrenomes')."""
    import os
    path = os.environ.get("ZSUSPECTS")
    if not path or not os.path.exists(path):
        print("(lista de suspeitos nao fornecida: defina ZSUSPECTS; ver docs/experiments.md)")
        return {}
    people, cur = {}, None
    for line in open(path, encoding="utf-8"):
        if ":" not in line or line.startswith("#"):
            continue
        tag, val = line.split(":", 1)
        val = val.split()
        if tag == "P":
            cur = " ".join(val); people[cur] = ([], [], [])
        elif cur and tag in "FML" and len(tag) == 1:
            people[cur]["FML".index(tag)].extend(val)
    return people

def suspects():
    people = load_people()
    print("\n=== Suspeitos: menor numero de erros entre as formas de 13 letras ===")
    for who, (fs, ms, ls) in people.items():
        forms = set()
        for f in fs + [x[0] for x in fs]:
            for m in [""] + ms + [x[0] for x in ms]:
                for l in ls:
                    for o in permutations([f, m, l]):
                        s = "".join(o)
                        if len(s) == 13:
                            forms.add(s)
        if not forms:
            print(f"   {who:28s} sem forma de 13 letras")
            continue
        sc = sorted((errors_str(s), s) for s in forms)
        best = [s for e, s in sc if e == sc[0][0]]
        print(f"   {who:28s} {len(forms):2d} formas; minimo {sc[0][0]} erro(s): {', '.join(best[:5])}")


def phrases(use_lm, nwords=3000, kmax=1):
    words = []
    for l in (HERE / "words.txt").read_text().splitlines()[:nwords]:
        w, c = l.split()
        words.append((w, int(c)))
    tot = sum(c for _, c in words)
    vocab = {w: c / tot for w, c in words}
    hits = {k: {} for k in range(kmax + 1)}
    # cabecas de 0-2 palavras, cauda = ultima palavra
    heads = {"": 1.0}
    for w, p in vocab.items():
        if len(w) <= 12:
            heads[w] = p
    small = sorted(vocab.items(), key=lambda x: -x[1])[:800]
    for a, pa in small:
        for b, pb in small:
            if len(a) + len(b) <= 12:
                heads[a + " " + b] = pa * pb
    tl = defaultdict(list)
    for t, p in vocab.items():
        tl[len(t)].append((t, p))
    tl = {L: (enc([t for t, _ in v]), [t for t, _ in v], [p for _, p in v]) for L, v in tl.items()}
    for h, hp in heads.items():
        hh = h.replace(" ", "")
        L = 13 - len(hh)
        if L not in tl:
            continue
        T, names, P = tl[L]
        M = np.concatenate([np.tile(np.frombuffer(hh.encode(), np.uint8), (len(T), 1)), T], 1) if hh else T
        e = errors_mat(M)
        for i in np.nonzero(e <= kmax)[0]:
            hits[int(e[i])][(h + " " + names[i]).strip()] = hp * P[i]
    print(f"\n=== Frases de 1-3 palavras ({nwords} palavras; 3 palavras usa as 800 mais comuns nas 2 primeiras) ===")
    for k in range(kmax + 1):
        print(f"   com exatamente {k} erro(s): {len(hits[k]):,} frases")
    if use_lm:
        import lm_search
        lm = lm_search.LM()
        for k in range(kmax + 1):
            cands = sorted(hits[k], key=lambda c: -hits[k][c])[:6000]
            sc = []
            for i in range(0, len(cands), 256):
                sc += lm.score(cands[i:i + 256])
            ranked = sorted(zip(sc, cands), reverse=True)
            print(f"   mais plausiveis com {k} erro(s) (Qwen2.5-1.5B, log-prob em nats):")
            for v, c in ranked[:20]:
                print(f"      {v:7.2f}  {c}")


if __name__ == "__main__":
    first, last = load_names(sys.argv[1])
    print("=== Nomes de homens nascidos 1920-1950: quantos encaixam com 0, 1, 2 erros ===")
    p13, mass, ex = pair_scan(first, last)
    report("nome + sobrenome", p13, mass)
    for k in (1, 2):
        print(f"   exemplos comuns com {k} erro(s): " + ", ".join(n for _, n in ex[k][:6]))
    import z13_analysis as za
    nick = defaultdict(float)
    for fn, w in first.items():
        for n in za.NICK.get(fn, []):
            nick[n] += w / len(za.NICK[fn])
    p13, mass, ex = pair_scan(nick, last)
    report("apelido + sobrenome", p13, mass)
    print("   exemplos comuns com 1 erro: " + ", ".join(n for _, n in ex[1][:6]))
    suspects()
    phrases("--lm" in sys.argv)
