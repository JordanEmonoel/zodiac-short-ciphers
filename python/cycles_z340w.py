"""Rodizio do Z340 na ordem ESCRITA (grade como foi desenhada) vs ordem de leitura."""
import sys, json, re
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]
src = open(__file__.replace("cycles_z340w.py", "cycles.py"), encoding="utf-8").read()
ns = {"__file__": __file__.replace("cycles_z340w.py", "cycles.py")}
exec(src[:src.index("w408, w340 = ")], ns)
z = ns["z340"]; ro = z["read_order"]
Pw = [None] * 340
for k, pos in enumerate(ro):
    Pw[pos] = z["plaintext"][k]
Cw, Pw = z["ascii"], "".join(Pw)
ns["rigidity"](Cw, Pw, "Z340 (ordem escrita)")
import numpy as np
w = ns["windows"](Cw, Pw)
print(f"janelas de 32 do Z340 na ordem escrita que passam: {np.mean(w):.1%}")
