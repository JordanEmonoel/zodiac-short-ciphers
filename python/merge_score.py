"""Junta as candidatas do Z32 de tres fontes (gramatica feita a mao, geracao livre restrita do Qwen, modelos de
frase do qwen3.5:9b) e da a todas os mesmos pesos: quadrigramas e log-prob do Qwen2.5-1.5B no CONTEXTO DAS CARTAS
(o mesmo CTX pre-registrado em qwen_constrained.py).
Uso: python -I merge_score.py   (le joint/z32_cands.tsv, joint/z32_weights.tsv, joint/z32_cands_llm.tsv,
     joint/z32_weights_llm.tsv, joint/z32_cands_tpl.tsv; escreve joint/z32_cands_all.tsv e joint/z32_weights_all.tsv)
"""
import math, sys
from pathlib import Path
import numpy as np

sys.argv = ["x", "0", "a", "b", "c"]
src = open("qwen_constrained.py", encoding="utf-8").read().split("if __name__")[0]
exec(src)   # carrega tok, model, ctx_ids, lm_scores, meaning

qg = np.load("quadgrams.npy")


def quad(s):
    t = [ord(c) - 65 for c in s]
    return float(sum(qg[((t[j] * 26 + t[j + 1]) * 26 + t[j + 2]) * 26 + t[j + 3]] for j in range(29))) * math.log(10)


C = {}   # letras -> {"m": set(meanings), "txt": texto, "src": set(fontes), "ctx": score}
for l in open("joint/z32_cands.tsv", encoding="utf-8"):
    k, m = l.rstrip("\n").split("\t")
    C.setdefault(k, {"m": set(), "txt": None, "src": set(), "ctx": None})
    C[k]["m"].update(m.split(";")); C[k]["src"].add("gramatica")
for l in open("joint/z32_weights.tsv", encoding="utf-8").read().splitlines()[1:]:
    t = l.split("\t")
    if t[0] in C: C[t[0]]["txt"] = t[3].lower()
wl = {}
for l in open("joint/z32_weights_llm.tsv", encoding="utf-8").read().splitlines()[1:]:
    t = l.split("\t"); wl[t[0]] = (float(t[2]), t[3])
for l in open("joint/z32_cands_llm.tsv", encoding="utf-8"):
    k, m = l.rstrip("\n").split("\t")
    e = C.setdefault(k, {"m": set(), "txt": None, "src": set(), "ctx": None})
    if "gramatica" not in e["src"]:
        e["src"].add("qwen livre"); e["m"].add(m)
        if e["txt"] is None and k in wl: e["txt"] = wl[k][1]
    if k in wl: e["ctx"] = wl[k][0]
for l in open("joint/z32_cands_tpl.tsv", encoding="utf-8"):
    k, m, txt = l.rstrip("\n").split("\t")
    e = C.setdefault(k, {"m": set(), "txt": None, "src": set(), "ctx": None})
    e["src"].add("modelos qwen9b"); e["m"].add(m)
    if e["txt"] is None: e["txt"] = txt
todo = [k for k, e in C.items() if e["ctx"] is None]
print(f"candidatas: {len(C)}; a pontuar no contexto agora: {len(todo)}", flush=True)
sc = lm_scores([C[k]["txt"] or k.lower() for k in todo])
for k, v in zip(todo, sc): C[k]["ctx"] = v
from collections import Counter
print("por fonte:", Counter("+".join(sorted(e["src"])) for e in C.values()))
with open("joint/z32_cands_all.tsv", "w", encoding="utf-8") as fc, open("joint/z32_weights_all.tsv", "w", encoding="utf-8") as fw:
    fw.write("frase\tquad_nats\tqwen_ctx_nats\ttexto\tfonte\n")
    for k in sorted(C):
        e = C[k]
        ms = sorted(e["m"] - {"-1,9,-1"}) or ["-1,9,-1"]
        fc.write(f"{k}\t{';'.join(ms)}\n")
        fw.write(f"{k}\t{quad(k):.4f}\t{e['ctx']:.4f}\t{e['txt'] or k}\t{'+'.join(sorted(e['src']))}\n")
print("ok")
