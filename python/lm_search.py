"""LM (Qwen2.5-1.5B via transformers) para cifras curtas estilo Z32.

Para cada frase inedita (unseen_sentences.txt, cortada em 32 letras):
  A) Re-ranking: zsolve gera K candidatos, entra o texto verdadeiro, o LM ranqueia.
  B) Busca guiada pelo LM: parte dos melhores candidatos do zsolve e faz hill climbing
     em lote (B propostas por passo, todas pontuadas numa passada do modelo).
     Diagnostico chave: LM(verdade) vs LM(achado). Se o achado pontua MAIS que a
     verdade, a ambiguidade e de fundo (o modelo prefere outra frase fluente).

Uso: .venv/Scripts/python lm_search.py [casos] [K] [passos] [lote] [inicios]
     .venv/Scripts/python lm_search.py --cipher "<cifra>"   (roda so a busca B numa cifra real)
"""
import os, random, subprocess, sys, time
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).parent))
from rank_experiment import segment, qscore, encrypt, ZS, HERE  # noqa: E402

MODEL = os.environ.get("ZLM", "Qwen/Qwen2.5-1.5B")
CONTEXT = "A line from a handwritten letter:\n"


class LM:
    def __init__(self):
        self.tok = AutoTokenizer.from_pretrained(MODEL)
        self.model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16).cuda().eval()
        self.ctx = self.tok.encode(CONTEXT)
        self.pad = self.tok.pad_token_id if self.tok.pad_token_id is not None else 0
        self.cache = {}

    @torch.no_grad()
    def score(self, sentences):
        """Soma exata de log-probs (nats) de cada frase dado o contexto. Com cache."""
        todo = [s for s in dict.fromkeys(sentences) if s not in self.cache]
        for i in range(0, len(todo), 128):
            chunk = todo[i:i + 128]
            seqs = [self.ctx + self.tok.encode(s.lower()) for s in chunk]
            L = max(map(len, seqs))
            ids = torch.full((len(seqs), L), self.pad, dtype=torch.long)
            mask = torch.zeros((len(seqs), L), dtype=torch.long)
            for j, s in enumerate(seqs):
                ids[j, :len(s)] = torch.tensor(s)
                mask[j, :len(s)] = 1
            ids, mask = ids.cuda(), mask.cuda()
            logp = torch.log_softmax(self.model(ids, attention_mask=mask).logits.float(), -1)
            tgt = logp[:, :-1].gather(2, ids[:, 1:, None])[..., 0]
            for j, s in enumerate(seqs):
                self.cache[chunk[j]] = float(tgt[j, len(self.ctx) - 1:len(s) - 1].sum())
        return [self.cache[s] for s in sentences]


def zsolve(cipher, k, restarts=1000, iters=30000):
    out = subprocess.run([str(ZS), str(HERE / "quadgrams.bin"), "ent", cipher, str(restarts), str(iters), "15", "1"],
                         capture_output=True, text=True, env={**os.environ, "ZTOP": str(k)}).stdout
    return [l.split()[-1] for l in out.splitlines()[1:] if l.strip()]


def key_from(cipher, plain):
    return {c: p for c, p in zip(cipher, plain)}


def apply(cipher, key):
    return "".join(key[c] for c in cipher)


def lm_search(lm, cipher, starts, steps, batch, rng):
    """Hill climbing em lote: a cada passo, B vizinhos (1-2 simbolos trocados), fica o melhor."""
    syms = sorted(set(cipher))
    best_all = (-1e18, None)
    for st in starts:
        key = key_from(cipher, st)
        cur_txt = apply(cipher, key)
        cur = lm.score([segment(cur_txt)])[0]
        stall = 0
        for _ in range(steps):
            props = []
            for _ in range(batch):
                k2 = dict(key)
                for _ in range(1 if rng.random() < 0.7 else 2):
                    k2[rng.choice(syms)] = chr(65 + rng.randrange(26))
                props.append(k2)
            txts = [apply(cipher, k) for k in props]
            segs = [segment(t) for t in txts]
            sc = lm.score(segs)
            i = int(np.argmax(sc))
            if sc[i] > cur:
                key, cur, cur_txt, stall = props[i], sc[i], txts[i], 0
            else:
                stall += 1
                if stall > 25:
                    break
        if cur > best_all[0]:
            best_all = (cur, cur_txt)
    return best_all


def acc(a, b):
    return sum(x == y for x, y in zip(a, b)) / len(b)


def main():
    lm = LM()
    rng = random.Random(7)
    if len(sys.argv) > 2 and sys.argv[1] == "--cipher":
        cipher = sys.argv[2]
        cands = zsolve(cipher, 200)
        lsc = lm.score([segment(c) for c in cands])
        order = np.argsort(lsc)[::-1]
        print("Re-ranking do zsolve pelo LM (top 10):")
        for i in order[:10]:
            print(f"  {lsc[i]:8.2f}  {segment(cands[i])}")
        starts = [cands[i] for i in order[:8]]
        sc, txt = lm_search(lm, cipher, starts, 400, 64, rng)
        print(f"\nBusca guiada pelo LM: {sc:8.2f}  {segment(txt)}")
        return
    ncases = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    K = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    steps = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    batch = int(sys.argv[4]) if len(sys.argv) > 4 else 64
    nstart = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    sents = [l.strip() for l in (HERE / "unseen_sentences.txt").read_text().splitlines() if l.strip()]
    rows = []
    for ci, s in enumerate(sents[:ncases]):
        truth = s.replace(" ", "")[:32]
        cipher = encrypt(truth, rng)
        t0 = time.time()
        cands = zsolve(cipher, K)
        found = truth in cands
        pool = cands + ([] if found else [truth])
        lsc = lm.score([segment(c) for c in pool])
        qsc = [qscore(c) for c in pool]
        rl = 1 + sorted(range(len(pool)), key=lambda i: -lsc[i]).index(pool.index(truth))
        rq = 1 + sorted(range(len(pool)), key=lambda i: -qsc[i]).index(pool.index(truth))
        # busca: comeca dos melhores candidatos do zsolve SEM a verdade
        cl = lm.score([segment(c) for c in cands])
        starts = [cands[i] for i in np.argsort(cl)[::-1][:nstart]]
        sc, txt = lm_search(lm, cipher, starts, steps, batch, rng)
        lt = lm.score([segment(truth)])[0]
        rows.append((rq, rl, len(pool), acc(txt, truth), sc, lt))
        print(f"[{ci+1:2}/{ncases}] {segment(truth):38s} dist={len(set(cipher))} "
              f"rerank quad={rq:3}/{len(pool)} lm={rl:3}/{len(pool)} | busca: acerto={acc(txt, truth):4.0%} "
              f"LM(achado)={sc:7.2f} LM(verdade)={lt:7.2f} -> {segment(txt)!r}  ({time.time()-t0:.0f}s)", flush=True)
    r = np.array([x[:4] for x in rows], dtype=float)
    print("\nRESUMO")
    print(f"re-ranking  quad: mediana={np.median(r[:,0]):.0f} top1={np.mean(r[:,0]==1):.0%} top10={np.mean(r[:,0]<=10):.0%}")
    print(f"re-ranking  LM  : mediana={np.median(r[:,1]):.0f} top1={np.mean(r[:,1]==1):.0%} top10={np.mean(r[:,1]<=10):.0%}")
    print(f"busca LM: acerto medio por letra={np.mean(r[:,3]):.0%}; "
          f"achado pontua acima da verdade em {np.mean([x[4] > x[5] for x in rows]):.0%} dos casos")


if __name__ == "__main__":
    main()
