"""Solver de substituicao homofonica (simulated annealing + quadrigramas).

Uso:
  python zodiac_solver.py build  <corpus.txt ...>      -> gera quadgrams.npy
  python zodiac_solver.py selftest                      -> valida em cifra sintetica
  python zodiac_solver.py solve  <cifra> [restarts]     -> top candidatos
"""
import sys, random, math, re, heapq
from collections import Counter
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
QG_FILE = HERE / "quadgrams.npy"
A = 26
# frequencia de letras do ingles (A..Z)
ENG = [.0817, .0149, .0278, .0425, .1270, .0223, .0202, .0609, .0697, .0015, .0077, .0403, .0241,
       .0675, .0751, .0193, .0010, .0599, .0633, .0906, .0276, .0098, .0236, .0015, .0197, .0007]


def clean(text):
    return re.sub(r"[^A-Z]", "", text.upper())


def build(paths):
    counts = np.zeros(A ** 4, dtype=np.float64)
    for p in paths:
        t = Path(p).read_text(encoding="utf-8", errors="ignore")
        # corta cabecalho/rodape do Gutenberg quando existirem
        s, e = t.find("*** START"), t.find("*** END")
        if s != -1 and e != -1:
            t = t[s:e]
        x = np.frombuffer(clean(t).encode(), dtype=np.uint8).astype(np.int64) - 65
        idx = ((x[:-3] * A + x[1:-2]) * A + x[2:-1]) * A + x[3:]
        counts += np.bincount(idx, minlength=A ** 4)
    total = counts.sum()
    logp = np.log10((counts + 0.01) / total).astype(np.float32)
    np.save(QG_FILE, logp)
    print(f"quadrigramas: {int(total):,} amostras -> {QG_FILE.name}")


def load_qg():
    return np.load(QG_FILE)


class Solver:
    def __init__(self, cipher, qg):
        self.cipher = cipher
        self.symbols = sorted(set(cipher))
        self.sidx = {s: i for i, s in enumerate(self.symbols)}
        self.ct = [self.sidx[c] for c in cipher]
        self.n = len(cipher)
        self.qg = qg
        # para cada simbolo, os indices de quadrigramas afetados
        self.affected = [sorted({j for p, c in enumerate(self.ct) if c == s
                                 for j in range(max(0, p - 3), min(self.n - 3, p + 1))})
                         for s in range(len(self.symbols))]

    def qscore(self, pt, j):
        return self.qg[((pt[j] * A + pt[j + 1]) * A + pt[j + 2]) * A + pt[j + 3]]

    def score(self, pt):
        return float(sum(self.qscore(pt, j) for j in range(self.n - 3)))

    W = 4.0  # peso da penalidade de frequencia de letras (anti "THETHETHE")

    def kl(self, cnt):
        # divergencia KL (log10) entre frequencia observada e a do ingles
        n = self.n
        return sum((c / n) * math.log10((c / n) / ENG[i]) for i, c in enumerate(cnt) if c)

    def full(self, pt, cnt):
        return self.score(pt) - self.W * self.n * self.kl(cnt)

    def run(self, iters, t0=None, rng=random):
        key = [rng.randrange(A) for _ in self.symbols]
        pt = [key[c] for c in self.ct]
        cnt = [0] * A
        for v in pt:
            cnt[v] += 1
        q = self.score(pt)
        pen = self.W * self.n * self.kl(cnt)
        cur = q - pen
        best, bkey = cur, key[:]
        t0 = t0 if t0 is not None else 3.0
        positions = [[p for p, c in enumerate(self.ct) if c == s] for s in range(len(self.symbols))]
        for it in range(iters):
            T = t0 * (1 - it / iters) + 1e-3
            s = rng.randrange(len(self.symbols))
            new = rng.randrange(A)
            old = key[s]
            if new == old:
                continue
            aff = self.affected[s]
            before = sum(self.qscore(pt, j) for j in aff)
            for p in positions[s]:
                pt[p] = new
            k = len(positions[s])
            cnt[old] -= k; cnt[new] += k
            npen = self.W * self.n * self.kl(cnt)
            delta = sum(self.qscore(pt, j) for j in aff) - before - (npen - pen)
            if delta >= 0 or rng.random() < math.exp(delta / T):
                key[s] = new
                cur += delta
                pen = npen
                if cur > best:
                    best, bkey = cur, key[:]
            else:
                cnt[old] += k; cnt[new] -= k
                for p in positions[s]:
                    pt[p] = old
        return best, "".join(chr(65 + bkey[c]) for c in self.ct)


def solve(cipher, restarts=200, iters=None, seed=1, top=25):
    qg = load_qg()
    sv = Solver(cipher, qg)
    iters = iters or max(20000, 400 * len(sv.symbols))
    rng = random.Random(seed)
    results = {}
    for r in range(restarts):
        sc, pt = sv.run(iters, rng=rng)
        if pt not in results or results[pt] < sc:
            results[pt] = sc
    ranked = heapq.nlargest(top, results.items(), key=lambda kv: kv[1])
    return sv, ranked


def selftest():
    """Cifra homofonica sintetica no estilo do Z408 (408 chars, ~54 simbolos)."""
    rng = random.Random(42)
    text = clean(
        "THE OLD LIGHTHOUSE KEEPER WATCHED THE STORM ROLL IN FROM THE WEST HE HAD SEEN MANY "
        "STORMS BEFORE BUT THIS ONE FELT DIFFERENT THE WIND HOWLED THROUGH THE ROCKS AND THE "
        "WAVES CLIMBED HIGHER THAN EVER HE LIT THE GREAT LAMP AND PRAYED THAT ANY SHIP OUT ON "
        "THE WATER WOULD SEE ITS LIGHT BEFORE THE REEF FOUND THEM FIRST NOBODY IN THE VILLAGE "
        "BELIEVED HIS STORIES ABOUT THE GHOST SHIP THAT APPEARED EVERY WINTER BUT TONIGHT HE "
        "WOULD FINALLY HAVE PROOF HE TOOK HIS OLD CAMERA AND CLIMBED THE STAIRS")[:408]
    # numero de homofonos proporcional a frequencia da letra
    freq = Counter(text)
    pool = [chr(c) for c in range(33, 127)]
    rng.shuffle(pool)
    homs, k = {}, 0
    for L in sorted(freq, key=freq.get, reverse=True):
        m = max(1, round(freq[L] / len(text) * 54))
        homs[L], k = pool[k:k + m], k + m
    cipher = "".join(rng.choice(homs[ch]) for ch in text)
    print(f"sintetica: {len(cipher)} chars, {len(set(cipher))} simbolos")
    sv, ranked = solve(cipher, restarts=2, iters=400000)
    pt = ranked[0][0]
    acc = sum(a == b for a, b in zip(pt, text)) / len(text)
    print(f"score {ranked[0][1]:.1f}  acerto por caractere: {acc:.1%}")
    print(pt[:120])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "build":
        build(sys.argv[2:])
    elif cmd == "selftest":
        selftest()
    elif cmd == "solve":
        c = sys.argv[2]
        rs = int(sys.argv[3]) if len(sys.argv) > 3 else 200
        sv, ranked = solve(c, restarts=rs)
        print(f"{len(c)} chars, {len(sv.symbols)} simbolos distintos, {rs} restarts")
        for pt, sc in ranked:
            print(f"{sc:8.2f}  {pt}")
