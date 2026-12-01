"""Diagrama de transicao de fase: acerto do solver vs tamanho da cifra e n de simbolos.

Para cada (tamanho L, simbolos S) gera T cifras homofonicas sinteticas a partir de
trechos de Moby Dick (fora do corpus dos quadrigramas), roda o zsolve (modo ent)
e mede o acerto por letra da melhor solucao. Sucesso = acerto >= 90%.
Saida: phase_grid.json
"""
import json, random, re, subprocess, sys, os
from pathlib import Path

HERE = Path(__file__).parent
ZS = HERE / "zsolve" / "target" / "release" / "zsolve.exe"
ENG = [.0817, .0149, .0278, .0425, .1270, .0223, .0202, .0609, .0697, .0015, .0077, .0403, .0241,
       .0675, .0751, .0193, .0010, .0599, .0633, .0906, .0276, .0098, .0236, .0015, .0197, .0007]
LENGTHS = [20, 32, 50, 75, 100, 125, 150, 200, 275, 400]
SYMBOLS = [26, 40, 54, 63, 80]
TRIALS = 10


def homophonic(nsym, rng):
    pool = [chr(c) for c in range(33, 127) if chr(c) != "@"]  # "@" no inicio = ler arquivo no zsolve
    rng.shuffle(pool)
    # cada letra >= 1 simbolo; sobras distribuidas proporcional a frequencia
    m = {L: 1 for L in range(26)}
    extra = nsym - 26
    for _ in range(extra):
        L = max(range(26), key=lambda i: ENG[i] / m[i])
        m[L] += 1
    homs, k = {}, 0
    for L in range(26):
        homs[chr(65 + L)], k = pool[k:k + m[L]], k + m[L]
    return homs


def main():
    corpus = sys.argv[1]
    t = Path(corpus).read_text(encoding="utf-8", errors="ignore")
    s, e = t.find("*** START"), t.find("*** END")
    letters = re.sub(r"[^A-Z]", "", (t[s:e] if s != -1 and e != -1 else t).upper())
    rng = random.Random(123)
    out_f = HERE / "phase_grid.json"
    res = json.loads(out_f.read_text()) if out_f.exists() else []
    done = {(r["S"], r["L"]) for r in res}
    for S in SYMBOLS:
        for L in LENGTHS:
            if (S, L) in done:
                continue
            accs = []
            for _ in range(TRIALS):
                i = rng.randrange(len(letters) - L)
                truth = letters[i:i + L]
                homs = homophonic(S, rng)
                cipher = "".join(rng.choice(homs[c]) for c in truth)
                restarts = 200 if L <= 75 else 48
                iters = max(20000, 2000 * len(set(cipher)))
                out = subprocess.run([str(ZS), str(HERE / "quadgrams.bin"), "ent", cipher,
                                      str(restarts), str(iters), "15", "1"],
                                     capture_output=True, text=True, env={**os.environ, "ZTOP": "1"}).stdout
                best = out.splitlines()[1].split()[-1]
                accs.append(sum(a == b for a, b in zip(best, truth)) / L)
            row = {"S": S, "L": L, "accs": accs,
                   "success": sum(a >= 0.9 for a in accs) / TRIALS,
                   "mean_acc": sum(accs) / TRIALS}
            res.append(row)
            print(f"S={S:3} L={L:4}  sucesso={row['success']:4.0%}  acerto_medio={row['mean_acc']:4.0%}", flush=True)
            (HERE / "phase_grid.json").write_text(json.dumps(res))


if __name__ == "__main__":
    main()
