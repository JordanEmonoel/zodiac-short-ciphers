"""Z13 (AENz0K0M0[NAM): tamanho do conjunto de solucoes + taxa de base de nomes.

Padrao (posicoes 1..13): 1=12, 3=11, 8=13, 5=7=9.
 - homofonico (frouxo): so essas igualdades sao exigidas
 - simples (estrito): alem disso, os 8 grupos de simbolos tem letras todas diferentes

Parte 1: todas as frases de 13 letras (inicio e fim em fronteira de palavra) dos 3 livros;
         quantas encaixam, e as mais plausiveis segundo o Qwen2.5-1.5B.
Parte 2: nomes completos (primeiro + sobrenome) com 13 letras, ponderados pela frequencia
         na populacao (nomes masculinos SSA 1920-1950 x sobrenomes do Censo 2000).

Uso: python z13_analysis.py <pasta_corpus> <pasta_nomes> [--lm]
"""
import csv, re, sys
from collections import defaultdict
from pathlib import Path

Z13 = "AENz0K0M0[NAM"
GROUPS = defaultdict(list)
for i, c in enumerate(Z13):
    GROUPS[c].append(i)
GROUPS = list(GROUPS.values())  # 8 grupos


def fits(s, strict=False):
    if len(s) != 13:
        return False
    for g in GROUPS:
        if len({s[i] for i in g}) != 1:
            return False
    if strict:
        letters = [s[g[0]] for g in GROUPS]
        return len(set(letters)) == len(letters)
    return True


def part1(corpus_dir, use_lm):
    phrases = defaultdict(int)
    for f in ["1342-0.txt", "1661-0.txt", "2701-0.txt"]:
        t = Path(corpus_dir, f).read_text(encoding="utf-8", errors="ignore")
        s, e = t.find("*** START"), t.find("*** END")
        words = re.findall(r"[A-Z]+", (t[s:e] if s != -1 and e != -1 else t).upper())
        for i in range(len(words)):
            acc, j = "", i
            while j < len(words) and len(acc) < 13:
                acc += words[j]; j += 1
                if len(acc) == 13:
                    phrases[" ".join(words[i:j])] += 1
    total = sum(phrases.values())
    loose = {p: n for p, n in phrases.items() if fits(p.replace(" ", ""))}
    strict = {p for p in loose if fits(p.replace(" ", ""), True)}
    print("=== PARTE 1: frases reais de 13 letras ===")
    print(f"janelas de 13 letras no corpus: {total:,} ({len(phrases):,} distintas)")
    print(f"encaixam no padrao (homofonico): {sum(loose.values()):,} janelas, {len(loose):,} frases distintas "
          f"-> 1 em {total / max(1, sum(loose.values())):,.0f}")
    print(f"encaixam no padrao (cifra simples): {len(strict):,} frases distintas")
    cands = sorted(loose)
    if use_lm and cands:
        import lm_search
        lm = lm_search.LM()
        sc = lm.score(cands)
        cands = [c for _, c in sorted(zip(sc, cands), reverse=True)]
        print("mais plausiveis segundo o Qwen2.5-1.5B (log-prob):")
        for c, v in sorted(zip(cands, sorted(sc, reverse=True)))[:0]:
            pass
        for c in cands[:25]:
            print(f"   {lm.cache[c]:7.2f}  {c}{'  [simples]' if c in strict else ''}")
    else:
        for c in cands[:25]:
            print("  ", c)
    return total, sum(loose.values())


def part2(names_dir):
    # primeiros nomes masculinos: media do percentual 1920-1950 (adultos em 1969)
    first = defaultdict(float)
    with open(Path(names_dir, "babynames.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if r["sex"] == "boy" and 1920 <= int(r["year"]) <= 1950:
                first[r["name"].upper()] += float(r["percent"]) / 31
    last = {}
    with open(Path(names_dir, "surnames.csv"), newline="") as f:
        for r in csv.DictReader(f):
            last[r["name"].upper()] = float(r["prop100k"]) / 1e5
    fp, lp = sum(first.values()), sum(last.values())
    p13 = p_fit = p_fit_strict = 0.0
    hits = []
    by_len_last = defaultdict(list)
    for l, w in last.items():
        by_len_last[len(l)].append((l, w))
    for fn, fw in first.items():
        need = 13 - len(fn)
        for ln, lw in by_len_last.get(need, []):
            w = fw / fp * lw / lp
            p13 += w
            s = fn + ln
            if fits(s):
                p_fit += w
                st = fits(s, True)
                p_fit_strict += w * st
                hits.append((w, fn, ln, st))
    hits.sort(reverse=True)
    print("\n=== PARTE 2: taxa de base de nomes (primeiro + sobrenome) ===")
    print(f"homens (nascidos 1920-1950) com nome+sobrenome de 13 letras: {p13:.1%} da populacao")
    print(f"desses, encaixam no padrao do Z13: 1 em {p13 / p_fit:,.0f} (homofonico), "
          f"1 em {p13 / max(p_fit_strict, 1e-12):,.0f} (cifra simples)")
    print(f"fracao de TODOS os homens com nome que encaixa: {p_fit:.5%} "
          f"-> ~{p_fit * 60e6:,.0f} homens adultos nos EUA em 1969 (pop. ~60 milhoes)")
    print(f"combinacoes distintas que encaixam: {len(hits):,}. Mais comuns:")
    for w, fn, ln, st in hits[:20]:
        print(f"   {fn} {ln}{'  [simples]' if st else ''}   (~{w * 60e6:,.0f} homens)")
    return p13, p_fit


NICK = {"ROBERT": ["BOB", "BOBBY", "ROB", "BOBBIE"], "WILLIAM": ["BILL", "BILLY", "WILL", "WILLIE"],
        "RICHARD": ["RICK", "RICH", "DICK", "RICKY"], "JAMES": ["JIM", "JIMMY", "JIMMIE"],
        "JOHN": ["JACK", "JOHNNY", "JOHNNIE"], "CHARLES": ["CHUCK", "CHARLIE"], "THOMAS": ["TOM", "TOMMY"],
        "JOSEPH": ["JOE", "JOEY"], "EDWARD": ["ED", "EDDIE", "TED", "TEDDY"], "MICHAEL": ["MIKE", "MICKEY"],
        "DONALD": ["DON", "DONNIE"], "RONALD": ["RON", "RONNIE"], "LAWRENCE": ["LARRY"], "GERALD": ["JERRY"],
        "KENNETH": ["KEN", "KENNY"], "ANTHONY": ["TONY"], "DANIEL": ["DAN", "DANNY"], "DAVID": ["DAVE"],
        "STEPHEN": ["STEVE"], "STEVEN": ["STEVE"], "RAYMOND": ["RAY"], "HAROLD": ["HAL", "HARRY"],
        "ALBERT": ["AL", "BERT"], "ALFRED": ["AL", "FRED"], "FREDERICK": ["FRED", "FREDDIE"],
        "ARTHUR": ["ART", "ARTIE"], "SAMUEL": ["SAM", "SAMMY"], "THEODORE": ["TED", "TEDDY"],
        "NICHOLAS": ["NICK"], "PATRICK": ["PAT"], "PETER": ["PETE"], "BENJAMIN": ["BEN"], "EUGENE": ["GENE"],
        "LEONARD": ["LEN", "LENNY"], "LEROY": ["ROY"], "PHILIP": ["PHIL"], "DOUGLAS": ["DOUG"],
        "GREGORY": ["GREG"], "TIMOTHY": ["TIM"], "MATTHEW": ["MATT"], "ANDREW": ["ANDY", "DREW"],
        "HENRY": ["HANK"], "WALTER": ["WALT"], "FRANCIS": ["FRANK"], "FRANKLIN": ["FRANK"],
        "VINCENT": ["VINCE"], "MARVIN": ["MARV"], "HERBERT": ["HERB"], "NORMAN": ["NORM"],
        "MELVIN": ["MEL"], "CLIFFORD": ["CLIFF"], "LEIGH": ["LEE"], "GARY": [], "EARL": []}


def part2b(names_dir):
    """Variantes: nome+meio+sobrenome, nome+inicial+sobrenome, apelido+sobrenome, sobrenome+nome."""
    first = defaultdict(float)
    with open(Path(names_dir, "babynames.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if r["sex"] == "boy" and 1920 <= int(r["year"]) <= 1950:
                first[r["name"].upper()] += float(r["percent"]) / 31
    fp = sum(first.values())
    first = {k: v / fp for k, v in first.items()}
    last = {}
    with open(Path(names_dir, "surnames.csv"), newline="") as f:
        for r in csv.DictReader(f):
            last[r["name"].upper()] = float(r["prop100k"]) / 1e5
    lp = sum(last.values())
    last = {k: v / lp for k, v in last.items()}
    by_len = defaultdict(list)
    for l, w in last.items():
        by_len[len(l)].append((l, w))
    nick = defaultdict(float)  # apelido herda o peso do nome formal (dividido entre os apelidos)
    for fn, w in first.items():
        for n in NICK.get(fn, []):
            nick[n] += w / len(NICK[fn])
    top_first = sorted(first.items(), key=lambda x: -x[1])[:600]  # nomes do meio: 600 mais comuns
    forms = {
        "nome + sobrenome": [((fn,), w) for fn, w in first.items()],
        "nome + inicial + sobrenome": [((fn, mn[0]), w * mw) for fn, w in top_first for mn, mw in top_first],
        "nome + nome do meio + sobrenome": [((fn, mn), w * mw) for fn, w in top_first for mn, mw in top_first],
        "apelido + sobrenome": [((n,), w) for n, w in nick.items()],
        "sobrenome + nome": None,
    }
    print("\n=== PARTE 2b: variantes de nome (homens nascidos 1920-1950) ===")
    print(f"{'forma':34s} {'tem 13 letras':>14s} {'encaixa | 13 letras':>22s} {'homens que encaixam*':>22s}")
    POP = 60e6
    def make_index(tails):
        """Para cada tamanho de cabeca h: (peso total das caudas, grupos que cruzam, chave -> caudas)."""
        tl = defaultdict(list)
        for t, w in tails.items():
            tl[len(t)].append((t, w))
        idx = {}
        for h in range(1, 13):
            cross = [g for g in GROUPS if min(g) < h <= max(g)]
            inner = [g for g in GROUPS if min(g) >= h]
            d = defaultdict(list)
            for t, w in tl.get(13 - h, []):
                if all(len({t[i - h] for i in g}) == 1 for g in inner) and \
                   all(len({t[i - h] for i in g if i >= h}) == 1 for g in cross):
                    d[tuple(t[max(g) - h] for g in cross)].append((t, w))
            idx[h] = (sum(w for _, w in tl.get(13 - h, [])), cross, d)
        return idx

    last_idx, first_idx = make_index(last), make_index(first)
    forms["sobrenome + nome"] = [((l,), w) for l, w in last.items()]
    for form, heads in forms.items():
        idx = first_idx if form == "sobrenome + nome" else last_idx
        p13 = pfit = 0.0
        hits = []
        for parts, w in heads:
            head = "".join(parts)
            h = len(head)
            if not 1 <= h <= 12:
                continue
            tot, cross, d = idx[h]
            p13 += w * tot
            if not all(len({head[i] for i in g}) == 1 for g in GROUPS if max(g) < h):
                continue
            if not all(len({head[i] for i in g if i < h}) == 1 for g in cross):
                continue
            for t, tw in d.get(tuple(head[min(g)] for g in cross), []):
                pfit += w * tw
                hits.append((w * tw, " ".join(parts) + " " + t))
        hits.sort(reverse=True)
        rate = f"1 em {p13 / pfit:,.0f}" if pfit else "nenhum"
        print(f"{form:34s} {p13:14.1%} {rate:>22s} {pfit * POP:22,.1f}")
        for w, h in hits[:5]:
            print(f"      ex.: {h}  (~{w * POP:,.1f} homens)")
    print("* estimativa para ~60 milhoes de homens adultos nos EUA em 1969; formas nao sao exclusivas.")


def part1b(nwords=3000, use_lm=True, top=40):
    """Enumera frases de 1-3 palavras (top-N do vocabulario) que encaixam no Z13, ranqueia com o Qwen."""
    words = []
    for l in (Path(__file__).parent / "words.txt").read_text().splitlines()[:nwords]:
        w, c = l.split()
        words.append((w, int(c)))
    tot = sum(c for _, c in words)
    vocab = {w: c / tot for w, c in words}
    # indice de "cauda" (ultima palavra) igual ao da parte 2b
    tl = defaultdict(list)
    for w, p in vocab.items():
        tl[len(w)].append((w, p))
    idx = {}
    for h in range(0, 13):
        cross = [g for g in GROUPS if min(g) < h <= max(g)]
        inner = [g for g in GROUPS if min(g) >= h]
        d = defaultdict(list)
        for t, p in tl.get(13 - h, []):
            if all(len({t[i - h] for i in g}) == 1 for g in inner) and \
               all(len({t[i - h] for i in g if i >= h}) == 1 for g in cross):
                d[tuple(t[max(g) - h] for g in cross)].append((t, p))
        idx[h] = (cross, d)

    def tails(head):
        h = len(head)
        cross, d = idx[h]
        if not all(len({head[i] for i in g}) == 1 for g in GROUPS if max(g) < h):
            return []
        if not all(len({head[i] for i in g if i < h}) == 1 for g in cross):
            return []
        return d.get(tuple(head[min(g)] for g in cross), [])

    hits = {}
    heads = [((), 1.0)]
    for depth in range(3):
        nxt = []
        for parts, p in heads:
            head = "".join(parts)
            for t, tp in tails(head):
                hits[" ".join(parts + (t,))] = p * tp
            if depth < 2:
                for w, wp in vocab.items():
                    if len(head) + len(w) <= 12:
                        nxt.append((parts + (w,), p * wp))
        heads = nxt
    print(f"\n=== PARTE 1b: frases de 1-3 palavras ({nwords} palavras mais comuns) que encaixam no Z13 ===")
    print(f"total de combinacoes que encaixam: {len(hits):,}")
    cands = sorted(hits, key=lambda k: -hits[k])
    if use_lm:
        import lm_search
        lm = lm_search.LM()
        sc = lm.score(cands)
        ranked = sorted(zip(sc, cands), reverse=True)
        print("mais plausiveis segundo o Qwen2.5-1.5B (log-prob):")
        for v, c in ranked[:top]:
            print(f"   {v:7.2f}  {c}{'  [simples]' if fits(c.replace(' ', ''), True) else ''}")
        # distribuicao: quantas frases a menos de X nats da melhor
        best = ranked[0][0]
        for gap in (2, 5, 10):
            print(f"   frases a ate {gap:2d} nats da melhor: {sum(1 for v, _ in ranked if v >= best - gap):,}")
    return hits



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

def suspect_forms():
    """Todas as formas de 13 letras de nomes de suspeitos discutidos publicamente (com apelidos)."""
    from itertools import permutations
    people = load_people()
    print("\n=== Suspeitos: todas as formas com 13 letras ===")
    for who, (fs, ms, ls) in people.items():
        forms = set()
        mids = [""] + ms + [m[0] for m in ms]
        firsts = fs + [f[0] for f in fs]
        for f in firsts:
            for m in mids:
                for l in ls:
                    for order in permutations([f, m, l]):
                        s = "".join(order)
                        if len(s) == 13:
                            forms.add(s)
        ok = [s for s in sorted(forms) if fits(s)]
        print(f"   {who:28s} {len(forms):3d} formas de 13 letras -> "
              + (f"ENCAIXAM: {', '.join(ok)}" if ok else "nenhuma encaixa"))
        if forms and not ok:
            print(f"      (ex. testadas: {', '.join(sorted(forms)[:6])})")


def suspects():
    # formas de 13 letras de nomes discutidos publicamente como suspeitos
    tests = sorted({f + l for _, (fs, ms, ls) in load_people().items() for f in fs for l in ls})
    print("\n=== Suspeitos (formas testadas) ===")
    for t in tests:
        print(f"   {t:18s} {len(t):2d} letras  -> {'ENCAIXA' if fits(t) else ('nao encaixa' if len(t) == 13 else 'tamanho errado')}")


if __name__ == "__main__":
    if "--only-names" not in sys.argv:
        part1(sys.argv[1], "--lm" in sys.argv)
        part2(sys.argv[2])
    if "--phrases" in sys.argv:
        part1b(use_lm="--lm" in sys.argv)
    else:
        part2b(sys.argv[2])
        suspect_forms()
