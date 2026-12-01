"""Z13 com outros tipos de erro de cifragem (1 erro de cada vez):

  troca    : dois simbolos vizinhos escritos na ordem trocada (texto de 13 letras)
  omissao  : o assassino pulou uma letra (texto de 14 letras, cifra tem 13)
  extra    : um simbolo a mais / nulo (texto de 12 letras, uma posicao da cifra e lixo)
  subst    : um simbolo errado (o modelo do z13_errors.py, para comparar)

Uso: python z13_errors2.py <pasta_nomes> [--lm]
"""
import sys
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import numpy as np
from z13_errors import GROUPS, POP, HERE, enc, load_names

BASE = [list(g) for g in GROUPS]


def errs(M, groups):
    e = np.zeros(len(M), dtype=np.int8)
    for g in groups:
        cols = [M[:, i] for i in g]
        if len(g) == 2:
            e += cols[0] != cols[1]
        else:
            a, b, c = cols
            n = (a == b).astype(np.int8) + (a == c) + (b == c)
            e += np.where(n == 3, 0, np.where(n >= 1, 1, 2)).astype(np.int8)
    return e


def drop_pos(j):
    """Grupos do Z13 sem a posicao j (para texto de 12 letras com 1 simbolo extra)."""
    out = []
    for g in BASE:
        h = [i - (i > j) for i in g if i != j]
        if len(h) > 1:
            out.append(h)
    return out


EXTRA_GROUPS = [drop_pos(j) for j in range(13)]

# modelo -> (tamanho do texto, funcao que diz se encaixa com 0 erros ou com 1 erro daquele tipo)
def fit_exact(M):
    return errs(M, BASE) == 0


def fit_subst(M):
    return errs(M, BASE) <= 1


def fit_swap(M):
    ok = errs(M, BASE) == 0
    for j in range(12):
        S = M.copy(); S[:, [j, j + 1]] = S[:, [j + 1, j]]
        ok |= errs(S, BASE) == 0
    return ok


def fit_omit(M):  # M tem 14 colunas
    ok = np.zeros(len(M), bool)
    for j in range(14):
        ok |= errs(np.delete(M, j, 1), BASE) == 0
    return ok


def fit_extra(M):  # M tem 12 colunas
    ok = np.zeros(len(M), bool)
    for gs in EXTRA_GROUPS:
        ok |= errs(M, gs) == 0
    return ok


MODELS = {
    "sem erro": (13, fit_exact),
    "1 simbolo errado": (13, fit_subst),
    "1 troca de vizinhos": (13, fit_swap),
    "1 letra omitida": (14, fit_omit),
    "1 simbolo extra/nulo": (12, fit_extra),
}


def single(s, model):
    n, f = MODELS[model]
    return len(s) == n and bool(f(enc([s]))[0])


def pair_scan(heads, tails, n, fit, keep=6):
    tl = defaultdict(list)
    for t, w in tails.items():
        tl[len(t)].append((t, w))
    tl = {L: (enc([t for t, _ in v]), np.array([w for _, w in v]), [t for t, _ in v]) for L, v in tl.items()}
    pn = pf = 0.0
    ex = []
    for h, hw in heads.items():
        L = n - len(h)
        if L not in tl or L < 1:
            continue
        T, W, names = tl[L]
        M = np.concatenate([np.tile(np.frombuffer(h.encode(), np.uint8), (len(T), 1)), T], 1)
        ok = np.nonzero(fit(M))[0]
        pn += hw * W.sum()
        if len(ok):
            pf += hw * W[ok].sum()
            ex += [(hw * W[i], f"{h} {names[i]}") for i in ok[np.argsort(-W[ok])[:keep]]]
    return pn, pf, sorted(ex, reverse=True)[:keep]


def names_part(names_dir):
    first, last = load_names(names_dir)
    import z13_analysis as za
    nick = defaultdict(float)
    for fn, w in first.items():
        for k in za.NICK.get(fn, []):
            nick[k] += w / len(za.NICK[fn])
    for label, heads in (("nome + sobrenome", first), ("apelido + sobrenome", nick)):
        print(f"\n=== {label} (homens nascidos 1920-1950, ~60 mi em 1969) ===")
        print(f"{'modelo':24s} {'tem o tamanho':>14s} {'encaixa | tamanho':>20s} {'homens':>10s}   exemplos")
        for m, (n, f) in MODELS.items():
            pn, pf, ex = pair_scan(heads, last, n, f)
            rate = f"1 em {pn / pf:,.0f}" if pf else "nenhum"
            print(f"{m:24s} {pn:14.1%} {rate:>20s} {pf * POP:10,.0f}   " + ", ".join(e for _, e in ex[:4]))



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
    print("\n=== Suspeitos: formas de 12, 13 e 14 letras sob cada modelo de erro ===")
    for who, (fs, ms, ls) in people.items():
        forms = set()
        for f in fs + [x[0] for x in fs]:
            for m in [""] + ms + [x[0] for x in ms]:
                for l in ls:
                    for o in permutations([f, m, l]):
                        forms.add("".join(o))
        res = []
        for m in MODELS:
            n = MODELS[m][0]
            ok = [s for s in sorted(forms) if single(s, m)]
            if ok:
                res.append(f"{m}: {', '.join(ok[:4])}")
        cnt = {n: sum(len(s) == n for s in forms) for n in (12, 13, 14)}
        print(f"   {who:26s} formas 12/13/14 letras = {cnt[12]}/{cnt[13]}/{cnt[14]} -> "
              + ("; ".join(res) if res else "nenhuma encaixa em nenhum modelo"))


def phrases(use_lm, nwords=3000, nsmall=800):
    words = []
    for l in (HERE / "words.txt").read_text().splitlines()[:nwords]:
        w, c = l.split()
        words.append((w, int(c)))
    tot = sum(c for _, c in words)
    vocab = {w: c / tot for w, c in words}
    heads = {"": 1.0, **{w: p for w, p in vocab.items() if len(w) <= 13}}
    small = sorted(vocab.items(), key=lambda x: -x[1])[:nsmall]
    for a, pa in small:
        for b, pb in small:
            if len(a) + len(b) <= 13:
                heads[a + " " + b] = pa * pb
    tl = defaultdict(list)
    for t, p in vocab.items():
        tl[len(t)].append((t, p))
    tl = {L: (enc([t for t, _ in v]), [t for t, _ in v]) for L, v in tl.items()}
    hits = {}
    for m, (n, f) in MODELS.items():
        hs = set()
        for h in heads:
            hh = h.replace(" ", "")
            L = n - len(hh)
            if L not in tl:
                continue
            T, names = tl[L]
            M = np.concatenate([np.tile(np.frombuffer(hh.encode(), np.uint8), (len(T), 1)), T], 1) if hh else T
            for i in np.nonzero(f(M))[0]:
                hs.add((h + " " + names[i]).strip())
        hits[m] = hs
    exact = hits["sem erro"]
    print(f"\n=== Frases de 1-3 palavras ({nwords} palavras; com 3 palavras, as 2 primeiras entre as {nsmall} mais comuns) ===")
    for m, hs in hits.items():
        print(f"   {m:24s} {len(hs):7,} frases")
    if use_lm:
        import lm_search
        lm = lm_search.LM()
        for m in ("1 troca de vizinhos", "1 letra omitida", "1 simbolo extra/nulo"):
            cands = sorted(hits[m] - exact)[:8000]
            sc = []
            for i in range(0, len(cands), 256):
                sc += lm.score(cands[i:i + 256])
            ranked = sorted(zip(sc, cands), reverse=True)
            print(f"   mais plausiveis com {m} (Qwen2.5-1.5B, nats):")
            for v, c in ranked[:15]:
                print(f"      {v:7.2f}  {c}")


if __name__ == "__main__":
    # testes de sanidade
    t = "ABCDEFEGEHCAG"  # encaixa sem erro (A=0,11; C=2,10; G=7,12; E=4,6,8)
    assert single(t, "sem erro")
    sw = t[:3] + t[4] + t[3] + t[5:]
    assert not single(sw, "sem erro") and single(sw, "1 troca de vizinhos")
    assert single(t[:5] + "Q" + t[5:], "1 letra omitida")
    assert single(t[:5] + t[6:], "1 simbolo extra/nulo")
    names_part(sys.argv[1])
    suspects()
    phrases("--lm" in sys.argv)
