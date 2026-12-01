"""Teste de esforco: o Z32 e 'dificil' (falta busca) ou 'impossivel' (falta informacao)?

Para cifras sinteticas com o perfil do Z32 (63 simbolos possiveis) e controles mais longos,
roda o zsolve (modo ent) com 3 niveis de esforco e mede:
  - acerto por letra da melhor solucao;
  - gap = score(melhor encontrada) - score(texto verdadeiro).
    gap > 0: o objetivo PREFERE uma resposta errada -> mais busca nao ajuda (limite de informacao).
    gap < 0 e acerto baixo: a verdade pontua melhor mas nao foi achada -> falta busca.
Depois roda o Z32 real com os mesmos esforcos e compara o score com o da verdade tipica.

Uso: python effort_test.py <corpus.txt>
"""
import json, os, random, re, statistics as st, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
ZS = Path(os.environ.get("ZSBIN", HERE / "zsolve" / "target" / "release" / "zsolve.exe"))
MODE, T0, W = os.environ.get("ZMODE", "ent"), os.environ.get("ZT0", "15"), os.environ.get("ZW", "1")
Z32 = "C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9"
EFFORTS = [("curto", 48, 20000), ("medio", 400, 200000), ("longo", 400, 1000000)]
LENGTHS = [int(x) for x in os.environ.get("ZLENS", "32,100,200,340").split(",")]
TRIALS = 10
S = 63
sys.path.insert(0, str(HERE))
from phase_grid import homophonic


def run(cipher, R, it, truth=None):
    args = [str(ZS), str(HERE / "quadgrams.bin"), MODE, cipher, str(R), str(it), T0, W]
    if truth:
        args.append(truth)
    out = subprocess.run(args, capture_output=True, text=True, env={**os.environ, "ZTOP": "5"}).stdout.splitlines()
    tsc = None
    if truth:
        tsc = float(out[1].split()[1]); out = out[1:]
    rows = [l.split() for l in out[1:] if l.strip()]
    return tsc, [(float(r[0]), r[-1]) for r in rows]


def main():
    t = Path(sys.argv[1]).read_text(encoding="utf-8", errors="ignore")
    s, e = t.find("*** START"), t.find("*** END")
    letters = re.sub(r"[^A-Z]", "", (t[s:e] if s != -1 and e != -1 else t).upper())
    rng = random.Random(7)
    res = {}
    print(f"objetivo={MODE} w={W} t0={T0}")
    print(f"{'L':>4} {'esforco':>7} {'acerto':>7} {'sucesso':>8} {'gap medio':>10} {'gap>0':>6}   (S={S}, {TRIALS} cifras)")
    truth_scores_32 = []
    for L in LENGTHS:
        cases = []
        for _ in range(TRIALS):
            i = rng.randrange(len(letters) - L)
            tr = letters[i:i + L]
            homs = homophonic(S, rng)
            cases.append((tr, "".join(rng.choice(homs[c]) for c in tr)))
        for name, R, it in EFFORTS:
            accs, gaps = [], []
            for tr, ci in cases:
                tsc, rows = run(ci, R, it, tr)
                best_sc, best = rows[0]
                accs.append(sum(a == b for a, b in zip(best, tr)) / L)
                gaps.append(best_sc - tsc)
                if L == 32 and name == "curto":
                    truth_scores_32.append(tsc)
            res[(L, name)] = (accs, gaps)
            print(f"{L:4d} {name:>7} {st.mean(accs):7.0%} {sum(a >= .9 for a in accs) / TRIALS:8.0%} "
                  f"{st.mean(gaps):10.1f} {sum(g > 0 for g in gaps):3d}/{TRIALS}", flush=True)

    print(f"\n=== Z32 real ({len(Z32)} simbolos, {len(set(Z32))} distintos) ===")
    print(f"score de textos verdadeiros de 32 letras (sinteticos): mediana {st.median(truth_scores_32):.1f}, "
          f"max {max(truth_scores_32):.1f}")
    tops = {}
    for name, R, it in EFFORTS:
        _, rows = run(Z32, R, it)
        tops[name] = rows
        print(f"  {name:6s} melhor score {rows[0][0]:7.1f}  " + "  ".join(p for _, p in rows[:3]), flush=True)
    sets = [set(p for _, p in tops[n][:5]) for n, _, _ in EFFORTS]
    print(f"  top-5 em comum entre medio e longo: {len(sets[1] & sets[2])}")
    json.dump({f"{L}|{n}": v for (L, n), v in res.items()}, open(HERE / f"effort_results_{MODE}{W}.json", "w"))


if __name__ == "__main__":
    main()
