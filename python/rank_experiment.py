"""Experimento: um LLM local (Qwen via Ollama) ranqueia melhor que quadrigramas?

Para N cifras homofonicas sinteticas de 32 letras (estilo Z32):
  1. zsolve gera os top-K candidatos (modo ent);
  2. o texto verdadeiro entra na lista se nao estiver;
  3. cada candidato e segmentado em palavras (DP com words.txt);
  4. pontua com quadrigramas e com o Qwen (log-prob forcado token a token via top_logprobs);
  5. compara a posicao do texto verdadeiro em cada ranking.

Uso: python rank_experiment.py <corpus.txt> [casos] [K]
"""
import json, math, random, re, subprocess, sys, os, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
ZS = HERE / "zsolve" / "target" / "release" / "zsolve.exe"
QG = np.load(HERE / "quadgrams.npy")
MODEL = "qwen3.5:9b"
SCORER = os.environ.get("ZSCORER", "qwen")  # qwen | gpt2
CONTEXT = "A line from a handwritten letter:\n"
TOPK = 20
FLOOR = -12.0  # log-prob (nats) quando o token nao aparece no top-20

# ---------- segmentacao em palavras ----------
WORDS = {}
_tot = 0
for l in (HERE / "words.txt").read_text().splitlines():
    w, c = l.split()
    WORDS[w] = int(c); _tot += int(c)
WLOG = {w: math.log10(c / _tot) for w, c in WORDS.items()}
ENG = [.0817, .0149, .0278, .0425, .1270, .0223, .0202, .0609, .0697, .0015, .0077, .0403, .0241,
       .0675, .0751, .0193, .0010, .0599, .0633, .0906, .0276, .0098, .0236, .0015, .0197, .0007]


def segment(s):
    n = len(s)
    best = [-1e18] * (n + 1); back = [0] * (n + 1); best[0] = 0
    for j in range(n):
        lc = math.log10(0.2)
        for i in range(j, min(n, j + 20)):
            lc += math.log10(ENG[ord(s[i]) - 65]) + (math.log10(0.8) if i > j else 0)
            w = s[j:i + 1]
            p = 0.1 * 10 ** lc + (0.9 * 10 ** WLOG[w] if w in WLOG else 0)
            c = best[j] + math.log10(p)
            if c > best[i + 1]:
                best[i + 1], back[i + 1] = c, j
    out, i = [], n
    while i > 0:
        out.append(s[back[i]:i]); i = back[i]
    return " ".join(reversed(out))


def qscore(s):
    x = [ord(c) - 65 for c in s]
    return float(sum(QG[((x[j] * 26 + x[j + 1]) * 26 + x[j + 2]) * 26 + x[j + 3]] for j in range(len(x) - 3)))


# ---------- Qwen: log-prob forcado ----------
def top_next(prompt):
    body = json.dumps({"model": MODEL, "prompt": prompt, "raw": True, "stream": False,
                       "logprobs": True, "top_logprobs": TOPK,
                       "options": {"num_predict": 1, "temperature": 0}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body,
                                 {"Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=120))
    return [(t["token"], t["logprob"]) for t in d["logprobs"][0]["top_logprobs"]]


def llm_score(sentence):
    """Soma de log-probs (nats) do texto, seguindo o token mais longo do top-20 que casa."""
    target = sentence.lower()
    prompt, pos, total = CONTEXT, 0, 0.0
    while pos < len(target):
        rest = target[pos:]
        cands = [(t, lp) for t, lp in top_next(prompt) if t and rest.startswith(t)]
        if not cands:
            # nao esta no top-20: penaliza e avanca uma palavra
            nxt = rest.find(" ", 1)
            step = rest if nxt == -1 else rest[:nxt]
            total += FLOOR
        else:
            step, lp = max(cands, key=lambda c: len(c[0]))
            total += lp
        prompt += step
        pos += len(step)
    return total


# ---------- GPT-2: log-prob exato, todos os candidatos numa passada ----------
_GPT2 = None


def gpt2_scores(sentences):
    """Soma exata de log-probs (nats) de cada frase, condicionada ao CONTEXT."""
    global _GPT2
    import torch
    from transformers import GPT2LMHeadModel, GPT2TokenizerFast
    if _GPT2 is None:
        name = os.environ.get("ZGPT2", "gpt2-large")
        tok = GPT2TokenizerFast.from_pretrained(name)
        model = GPT2LMHeadModel.from_pretrained(name, torch_dtype=torch.float16).cuda().eval()
        _GPT2 = (tok, model)
    tok, model = _GPT2
    ctx = [tok.bos_token_id] + tok.encode(CONTEXT)
    seqs = [ctx + tok.encode(s.lower()) for s in sentences]
    L = max(map(len, seqs))
    ids = torch.full((len(seqs), L), tok.eos_token_id, dtype=torch.long)
    mask = torch.zeros((len(seqs), L), dtype=torch.long)
    for i, s in enumerate(seqs):
        ids[i, :len(s)] = torch.tensor(s)
        mask[i, :len(s)] = 1
    ids, mask = ids.cuda(), mask.cuda()
    with torch.no_grad():
        logp = torch.log_softmax(model(ids, attention_mask=mask).logits.float(), -1)
    tgt = logp[:, :-1].gather(2, ids[:, 1:, None])[..., 0]
    out = []
    for i, s in enumerate(seqs):
        out.append(float(tgt[i, len(ctx) - 1:len(s) - 1].sum()))
    return out


# ---------- cifras sinteticas ----------
def make_cases(corpus, n, rng):
    t = Path(corpus).read_text(encoding="utf-8", errors="ignore")
    s, e = t.find("*** START"), t.find("*** END")
    t = t[s:e] if s != -1 and e != -1 else t
    words = re.findall(r"[A-Za-z]+", t)
    cases = []
    while len(cases) < n:
        i = rng.randrange(len(words) - 20)
        txt = "".join(words[i:i + 20]).upper()[:32]
        if len(txt) == 32:
            cases.append(txt)
    return cases


def encrypt(txt, rng):
    pool = [chr(c) for c in range(33, 127) if chr(c) not in "\"'\\`$@"]
    rng.shuffle(pool)
    homs, k = {}, 0
    for i, L in enumerate("ETAOINSHRDLCUMWFGYPBVKJXQZ"):
        m = max(1, round(ENG[ord(L) - 65] * 63))
        homs[L], k = pool[k:k + m], k + m
    return "".join(rng.choice(homs[c]) for c in txt)


def main():
    corpus = sys.argv[1]
    ncases = int(sys.argv[2]) if len(sys.argv) > 2 else 15
    K = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    rng = random.Random(2026)
    res = []
    for ci, truth in enumerate(make_cases(corpus, ncases, rng)):
        cipher = encrypt(truth, rng)
        out = subprocess.run([str(ZS), str(HERE / "quadgrams.bin"), "ent", cipher, "1000", "30000", "15", "1"],
                             capture_output=True, text=True, env={**os.environ, "ZTOP": str(K)}).stdout
        cands = [l.split()[-1] for l in out.splitlines()[1:] if l.strip()]
        found = truth in cands
        if not found:
            cands.append(truth)
        segs = [segment(c) for c in cands]
        if SCORER == "gpt2":
            ls = gpt2_scores(segs)
        else:
            with ThreadPoolExecutor(4) as ex:
                ls = list(ex.map(llm_score, segs))
        rows = [(c, s, qscore(c), l) for c, s, l in zip(cands, segs, ls)]
        rq = sorted(rows, key=lambda r: -r[2]); rl = sorted(rows, key=lambda r: -r[3])
        pq = 1 + [r[0] for r in rq].index(truth); pl = 1 + [r[0] for r in rl].index(truth)
        res.append((pq, pl, len(rows)))
        print(f"[{ci+1:2}/{ncases}] {segment(truth):40s} distintos={len(set(cipher))} "
              f"solver_achou={found}  pos_quad={pq:3}/{len(rows)}  pos_lm={pl:3}/{len(rows)}  "
              f"lm_top1={rl[0][1]!r}", flush=True)
    pq = np.array([r[0] for r in res]); pl = np.array([r[1] for r in res])
    print("\nRESUMO")
    for name, p in (("quadrigramas", pq), (SCORER, pl)):
        print(f"{name:13s} mediana={np.median(p):5.1f}  top1={np.mean(p==1):4.0%}  "
              f"top5={np.mean(p<=5):4.0%}  top10={np.mean(p<=10):4.0%}")
    print(f"{SCORER} melhor em {np.mean(pl<pq):.0%} dos casos, empate {np.mean(pl==pq):.0%}")


if __name__ == "__main__":
    main()
