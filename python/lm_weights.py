"""Passo 1 do modelo conjunto: pesos de frase (prior) para as candidatas do Z32, fixados antes de ver o posterior.

  quadrigramas: soma dos log-probs de quadrigramas das 32 letras (mesma tabela do solver), em nats;
  qwen: log-prob (nats) da frase com espacos sob Qwen2.5-1.5B local, contexto "A line from a handwritten letter:".
A frase com espacos sai da segmentacao pelo vocabulario da propria gramatica (menor numero de palavras).
Uso: python -I lm_weights.py joint/z32_cands.tsv joint/z32_weights.tsv
"""
import math, sys
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = Path(__file__).parent
src, dst = sys.argv[1], sys.argv[2]
cands = [l.split("\t")[0] for l in open(src, encoding="utf-8") if l.strip()]

VOC = """IT IS ITS THE BOMB AT GO DIG SET FIND LOOK FROM DIABLO MT MOUNT BURIED PLANTED HIDDEN LOCATED TO OUT WALK
MEASURE COUNT ALONG AND THEN PLUS BY ON OUTWARD OUTWARDS AWAY CENTER ZERO RADIAN RADIANS RAD RADS INCH INCHES IN INS
MAP THERE HERE THAT LINE PEAK TOP MTN A HALF QUARTER QUARTERS EIGHTH EIGHTHS POINT OCLOCK ONE TWO THREE FOUR FIVE SIX
SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN TWENTY""".split()
VOC = set(VOC)


def segment(s):
    best = [None] * (len(s) + 1)
    best[0] = []
    for i in range(1, len(s) + 1):
        for j in range(max(0, i - 12), i):
            w = s[j:i]
            if best[j] is not None and w in VOC:
                cand = best[j] + [w]
                if best[i] is None or len(cand) < len(best[i]):
                    best[i] = cand
    return " ".join(best[-1]) if best[-1] else s


qg = np.load(HERE / "quadgrams.npy")
A = 26


def quad(s):
    t = [ord(c) - 65 for c in s]
    return float(sum(qg[((t[j] * A + t[j + 1]) * A + t[j + 2]) * A + t[j + 3]] for j in range(len(t) - 3))) * math.log(10)


MODEL, CONTEXT = "Qwen/Qwen2.5-1.5B", "A line from a handwritten letter:\n"
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16).cuda().eval()
ctx = tok.encode(CONTEXT)
pad = tok.pad_token_id if tok.pad_token_id is not None else 0


@torch.no_grad()
def lm_scores(sents, bs=128):
    out = []
    for i in range(0, len(sents), bs):
        seqs = [ctx + tok.encode(s.lower()) for s in sents[i:i + bs]]
        L = max(map(len, seqs))
        ids = torch.full((len(seqs), L), pad, dtype=torch.long)
        mask = torch.zeros((len(seqs), L), dtype=torch.long)
        for j, s in enumerate(seqs):
            ids[j, :len(s)] = torch.tensor(s)
            mask[j, :len(s)] = 1
        ids, mask = ids.cuda(), mask.cuda()
        logp = torch.log_softmax(model(ids, attention_mask=mask).logits.float(), -1)
        tgt = logp[:, :-1].gather(2, ids[:, 1:, None])[..., 0]
        out += [float(tgt[j, len(ctx) - 1:len(s) - 1].sum()) for j, s in enumerate(seqs)]
    return out


spaced = [segment(s) for s in cands]
bad = sum(1 for s, t in zip(cands, spaced) if t == s)
print(f"{len(cands)} candidatas; sem segmentacao: {bad}")
q = [quad(s) for s in cands]
m = lm_scores(spaced)
with open(dst, "w", encoding="utf-8") as f:
    f.write("frase\tquad_nats\tqwen_nats\tcom_espacos\n")
    for s, a, b, t in zip(cands, q, m, spaced):
        f.write(f"{s}\t{a:.4f}\t{b:.4f}\t{t}\n")
for name, v in (("quadrigramas", q), ("qwen", m)):
    o = np.argsort(v)[::-1][:5]
    print(name, "melhores:", [spaced[i] for i in o])
