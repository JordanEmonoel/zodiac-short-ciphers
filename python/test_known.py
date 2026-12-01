"""Teste de validacao: nossos metodos nos codigos ja resolvidos do Zodiaco (Z408 e Z340).

Transcricoes: Ciphers.txt do projeto zodiac-killer-ciphers (D. Oranchak).
Transposicao do Z340: a de Oranchak/Blake/Van Eycke (2020), como implementada por N. Kopal.

Uso: python test_known.py <pasta_com_Ciphers.txt> [restarts]
"""
import os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).parent
ZS = HERE / "zsolve" / "target" / "release" / "zsolve.exe"

src = Path(sys.argv[1], "Ciphers.txt").read_text(encoding="utf-8")
Z340 = re.search(r'new Cipher\("Z340: Zodiac killer\'s unsolved 340 cipher", "([^"]+)"', src).group(1)
Z408 = re.search(r'new Cipher\("Z408: Zodiac killer\'s solved 408 cipher","([^"]+)"', src).group(1)
Z408 = Z408.replace("\\\\", "\\")
SOL408 = re.search(r'Z408_SOLUTION = "([^"]+)"', src).group(1).upper()
assert len(Z340) == 340 and len(Z408) == 408 == len(SOL408), (len(Z340), len(Z408), len(SOL408))

# trecho conhecido do inicio da solucao do Z340 (2020), so para medir o acerto do 1o bloco
SOL340_START = "IHOPEYOUAREHAVINGLOTSOFFUNINTRYINGTOCATCHME"


def untranspose340(c):
    def walk(block, skip=None):
        x = y = 0; out = []
        for _ in range(153):
            if not (skip and skip(x, y)):
                out.append(block[x + y * 17])
            x, y = (x + 2) % 17, (y + 1) % 9
        return "".join(out)
    b1 = walk(c[:153])
    b2 = c[153:306]
    b2 = b2[:88] + b2[101] + b2[88:]          # corrige o erro de deslocamento da linha 6
    b2 = b2[:102] + b2[103:]
    b2 = walk(b2, lambda x, y: y == 0 and 11 <= x < 17) + b2[11:17]
    return b1 + b2 + c[306:]


def solve(cipher, mode="ent", restarts=48, iters=None, t0="15", w="1", top=1):
    iters = iters or max(20000, 2000 * len(set(cipher)))
    t = time.time()
    out = subprocess.run([str(ZS), str(HERE / "quadgrams.bin"), mode, cipher, str(restarts), str(iters), t0, w],
                         capture_output=True, text=True, env={**os.environ, "ZTOP": str(top)}).stdout
    lines = [l for l in out.splitlines()[1:] if l.strip()]
    return [l.split()[-1] for l in lines], time.time() - t


def acc(a, b):
    n = min(len(a), len(b))
    return sum(x == y for x, y in zip(a[:n], b[:n])) / n


def show(title, cipher, truth, mode, R):
    best, dt = solve(cipher, mode, R, t0=("15" if mode == "ent" else "3"))
    b = best[0]
    a = f"{acc(b, truth):5.1%}" if truth else "  ?  "
    print(f"{title:42s} {len(cipher):4d} simb, {len(set(cipher)):2d} distintos  modo={mode:4s} acerto={a}  ({dt:5.1f}s)")
    for i in range(0, min(len(b), 170), 85):
        print("      " + b[i:i + 85])
    sys.stdout.flush()
    return b


if __name__ == "__main__":
    R = int(sys.argv[2]) if len(sys.argv) > 2 else 48
    print("=== Z408 (solucao conhecida, 1969) ===")
    for mode in ("ent", "crp"):
        show("Z408 completo", Z408, SOL408, mode, R)
    for k in range(3):
        show(f"Z408 so a secao {k + 1}", Z408[136 * k:136 * (k + 1)], SOL408[136 * k:136 * (k + 1)], "ent", R)
    show("Z408 primeiros 200", Z408[:200], SOL408[:200], "ent", R)
    show("Z408 primeiros 270", Z408[:270], SOL408[:270], "ent", R)

    print("\n=== Z340 ===")
    show("Z340 como foi escrito (sem destransposicao)", Z340, None, "ent", R)
    U = untranspose340(Z340)
    assert len(U) == 340
    show("Z340 destransposto (metodo de 2020)", U, SOL340_START, "ent", R)
    show("Z340 destransposto (metodo de 2020)", U, SOL340_START, "crp", R)
