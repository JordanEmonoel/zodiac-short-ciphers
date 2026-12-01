"""Densidade de estados: quantas chaves pontuam tao bem quanto um texto verdadeiro?

Para o Z32 real e cifras sinteticas (S=63) de 32/75/125 letras, com 4-gramas e 5-gramas:
  N(>=E_verdade)  para cifras sinteticas (E da propria verdade)
  N(>=p50, p90, max de textos reais de L letras) para o Z32
Saida: dos_results.json + tabela.
"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
D = str(HERE / "dos" / "target" / "release" / "dos.exe")
C = sys.argv[1]
import os
MODELS = {"4g": ("quadgrams.bin", 1), "5g": ("g5_wortschatz.txt", 20)}
MODELS = {k: v for k, v in MODELS.items() if k in os.environ.get("DOS_MODELS", "4g,5g").split(",")}
LENS = [int(x) for x in os.environ.get("DOS_LENS", "32,75,125").split(",")]
Z32 = "C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9"
items = [x for x in json.load(open(HERE / "az_truth.json")) if x["S"] == 63 and x["L"] in LENS and int(x["name"][-1]) < 2]


def sh(*a):
    return subprocess.run([D, *map(str, a)], capture_output=True, text=True, cwd=HERE).stdout


def curve(out):
    pts = []
    for l in out.splitlines():
        a = l.split()
        try:
            pts.append((float(a[0]), float(a[2])))
        except (ValueError, IndexError):
            pass
    return pts


def n_ge(pts, e):
    """log10 N(>=e) pela borda de bin mais proxima abaixo de e; None se e acima do topo visitado"""
    below = [p for p in pts if p[0] <= e]
    return below[-1][1] if below and e <= pts[-1][0] + (pts[-1][0] - pts[-2][0]) else None


def job(args):
    name, cipher, truth, mk = args
    f, bw = MODELS[mk]
    out = sh("wl", f, cipher, bw, 11)
    r = {"name": name, "model": mk, "curve": curve(out), "head": out.splitlines()[0]}
    if truth:
        r["E_truth"] = float(sh("score", f, truth))
    else:
        q = sh("truth", f, C, 32, 20000).split()
        r["ref"] = dict(zip(q[::2], map(float, q[1::2])))
    print("pronto", name, mk, flush=True)
    with open(HERE / "dos_partial.jsonl", "a") as fh:  # grava cada caso ao terminar
        fh.write(json.dumps(r) + "\n")
    return r


jobs = [("Z32", Z32, None, m) for m in MODELS] + [(x["name"], x["cipher"], x["truth"], m) for x in items for m in MODELS]
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(job, jobs))
json.dump(res, open(HERE / "dos_results.json", "w"))

print(f"\n{'cifra':12s} {'modelo':6s} {'log10 chaves':>12s}  log10 N(pontuacao >= nivel da verdade)")
for r in res:
    tot = r["curve"][0][1]
    if "E_truth" in r:
        v = n_ge(r["curve"], r["E_truth"])
        s = f"{v:6.2f}" if v is not None else "  <0 (acima do topo visitado)"
        print(f"{r['name']:12s} {r['model']:6s} {tot:12.2f}  verdade E={r['E_truth']:.1f}: {s}")
    else:
        parts = []
        for k in ("p50", "p90", "max"):
            v = n_ge(r["curve"], r["ref"][k])
            parts.append(f"{k}={v:.2f}" if v is not None else f"{k}=<0")
        print(f"{r['name']:12s} {r['model']:6s} {tot:12.2f}  textos reais 32 letras: " + "  ".join(parts))
