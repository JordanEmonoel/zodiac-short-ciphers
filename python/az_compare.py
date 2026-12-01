"""Comparacao zsolve x AZdecrypt nas mesmas cifras sinteticas.

  python az_compare.py make <corpus.txt>   -> az_batch.txt (formato "Batch ciphers (substitution)"
                                              do AZdecrypt, com solution_plaintext) + az_truth.json
  python az_compare.py zsolve              -> roda o zsolve (esforco curto e longo) nas mesmas cifras
  python az_compare.py az <saida_az.txt>   -> le o texto que o AZdecrypt mostra no fim do batch
                                              (acuracias individuais) e compara
"""
import json, os, random, re, statistics as st, subprocess, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ZS = HERE / "zsolve" / "target" / "release" / "zsolve.exe"
sys.path.insert(0, str(HERE))
from phase_grid import homophonic

GRID = [(L, S) for S in (54, 63) for L in (32, 75, 125, 175, 225, 275, 340)]
TRIALS = 8


def make(corpus):
    t = Path(corpus).read_text(encoding="utf-8", errors="ignore")
    s, e = t.find("*** START"), t.find("*** END")
    letters = re.sub(r"[^A-Z]", "", (t[s:e] if s != -1 and e != -1 else t).upper())
    rng = random.Random(2027)
    items, out = [], []
    for L, S in GRID:
        for k in range(TRIALS):
            i = rng.randrange(len(letters) - L)
            tr = letters[i:i + L]
            homs = homophonic(S, rng)
            ci = "".join(rng.choice(homs[c]) for c in tr)
            name = f"L{L}_S{S}_{k}"
            items.append({"name": name, "L": L, "S": S, "cipher": ci, "truth": tr})
            rows = [ci[j:j + 17] for j in range(0, len(ci), 17)]  # 17 colunas, como os do Zodiaco
            prow = [tr[j:j + 17] for j in range(0, len(tr), 17)]
            out += [f"cipher_information={name}", *rows, "solution_plaintext=", *prow, ""]
    with open(HERE / "az_batch.txt", "w", encoding="ascii", newline="") as f:  # sem traducao: CRLF exato
        f.write("\r\n".join(out) + "\r\n")
    json.dump(items, open(HERE / "az_truth.json", "w"))
    print(f"{len(items)} cifras -> az_batch.txt")


def zsolve():
    items = json.load(open(HERE / "az_truth.json"))
    res = defaultdict(dict)
    for name, R, it in (("curto", 48, 20000), ("longo", 400, 1000000)):
        for x in items:
            out = subprocess.run([str(ZS), str(HERE / "quadgrams.bin"), "ent", x["cipher"], str(R), str(it), "15", "1"],
                                 capture_output=True, text=True, env={**os.environ, "ZTOP": "1"}).stdout
            best = out.splitlines()[1].split()[-1]
            res[name][x["name"]] = sum(a == b for a, b in zip(best, x["truth"])) / x["L"]
        print(f"zsolve {name} pronto", flush=True)
    json.dump(res, open(HERE / "az_zsolve.json", "w"))
    table(res)


def table(res):
    items = json.load(open(HERE / "az_truth.json"))
    cols = list(res)
    print(f"{'S':>3} {'L':>4}  " + "  ".join(f"{c:>18}" for c in cols) + "   (acerto medio / % com >=90%)")
    for L, S in GRID:
        names = [x["name"] for x in items if x["L"] == L and x["S"] == S]
        cells = []
        for c in cols:
            v = [res[c][n] for n in names if n in res[c]]
            cells.append(f"{st.mean(v):6.0%} / {sum(a >= .9 for a in v) / len(v):4.0%}" if v else " " * 18)
        print(f"{S:3d} {L:4d}  " + "  ".join(f"{c:>18}" for c in cells))


def az(path):
    """Extrai 'nome: acuracia' do texto do AZdecrypt (acuracias individuais) e junta com o zsolve."""
    txt = Path(path).read_text(encoding="utf-8", errors="ignore")
    acc = {}
    for m in re.finditer(r"(L\d+_S\d+_\d+)\D{0,20}?(\d+(?:\.\d+)?)\s*%", txt):
        acc[m.group(1)] = float(m.group(2)) / 100
    print(f"AZdecrypt: {len(acc)} acuracias lidas")
    res = json.load(open(HERE / "az_zsolve.json")) if (HERE / "az_zsolve.json").exists() else {}
    res["AZdecrypt"] = acc
    table(res)


if __name__ == "__main__":
    {"make": lambda: make(sys.argv[2]), "zsolve": zsolve, "az": lambda: az(sys.argv[2])}[sys.argv[1]]()
