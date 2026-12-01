"""Geracao RESTRITA com Qwen2.5-1.5B (local, GPU): o LLM escreve a frase do codigo do Monte Diablo e, a cada token,
so pode escolher tokens que mantem (a) no maximo 32 letras e (b) as 3 repeticoes do Z32: letra[0]=letra[25],
letra[1]=letra[31], letra[5]=letra[13]. Numeros so por extenso (o Z32 so tem letras). Para ao chegar em 32 letras.

PRE-REGISTRADO: contexto CTX abaixo (trechos das cartas de 26/06/1970 e 26/07/1970), temperatura 1, sem top-k/top-p,
N amostras. Depois: cada frase recebe log-prob da frase inteira (sem restricao) sob o mesmo contexto; as frases da
gramatica tambem sao repontuadas sob este contexto (item 1: "ler a frase no contexto das cartas").
Uso: python -I qwen_constrained.py <amostras> <z32_cands.tsv> <saida_cands.tsv> <saida_pesos.tsv>
"""
import re, sys, time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

N = int(sys.argv[1])
GRAM, OUT_C, OUT_W = sys.argv[2], sys.argv[3], sys.argv[4]
CTX = ('In June 1970 the Zodiac mailed a road map with his crosshair drawn on Mount Diablo, marked "0 is to be set '
       'to Mag. N.", and wrote: "The Map coupled with this code will tell you where the bomb is set. You have untill '
       'next Fall to dig it up." A month later he added: "PS. The Mt. Diablo Code concerns Radians & # inches along '
       'the radians." Written out in plain words, the code says: "')
PAIRS = [(0, 25), (1, 31), (5, 13)]
MAXL = 32

tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B")
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-1.5B", dtype=torch.float16).cuda().eval()
dev = "cuda"
V = model.get_input_embeddings().weight.shape[0]

# letras de cada token; tokens validos = so letras ASCII, espaco e pontuacao simples
ok_chars = set(" ,.'-&;:")
W = 16
T = torch.zeros((V, W), dtype=torch.uint8)
lens = torch.full((V,), 99, dtype=torch.int64)
valid = torch.zeros(V, dtype=torch.bool)
for i in range(len(tok)):
    s = tok.decode([i])
    if not s or any(not ((c.isascii() and c.isalpha()) or c in ok_chars) for c in s):
        continue
    L = [ord(c.upper()) - 64 for c in s if c.isalpha()]
    if len(L) > W:
        continue
    valid[i] = True
    lens[i] = len(L)
    if L:
        T[i, :len(L)] = torch.tensor(L, dtype=torch.uint8)
T, lens, valid = T.to(dev), lens.to(dev), valid.to(dev)
print(f"vocabulario {V}, tokens validos {int(valid.sum())}")


def mask_for(letters):
    """mascara de tokens permitidos dado o prefixo de letras (lista de ints 1..26)."""
    L = len(letters)
    m = valid & (lens + L <= MAXL) & (lens > 0)   # todo token precisa avancar (evita laco de pontuacao)
    for a, b in PAIRS:
        ob = b - L
        if 0 <= ob < W:
            if a < L:
                cond = (lens <= ob) | (T[:, ob] == letters[a])
            else:
                oa = a - L
                cond = (lens <= ob) | (T[:, ob] == T[:, oa])
            m &= cond
    return m


ctx_ids = tok.encode(CTX)
# 2o contexto SO para gerar (decidido apos um piloto de 8 amostras que fugiam do tema); a pontuacao usa CTX
CTX2 = CTX[:CTX.index("Written out")] + 'Written out in plain words, with the numbers spelled out, the code gives the radians and the inches: "'
ctx2_ids = tok.encode(CTX2)


@torch.no_grad()
def sample_batch(B, gen, cids=None):
    cids = cids or ctx_ids
    ids = torch.tensor([cids] * B, device=dev)
    out = model(ids, use_cache=True)
    past, logits = out.past_key_values, out.logits[:, -1].float()
    letters = [[] for _ in range(B)]
    texts = [[] for _ in range(B)]
    done = [False] * B
    dead = [False] * B
    for _ in range(40):
        nxt = []
        for j in range(B):
            if done[j] or dead[j]:
                nxt.append(tok.encode(" ")[0]); continue
            m = mask_for(letters[j])
            if not bool(m.any()):
                dead[j] = True; nxt.append(tok.encode(" ")[0]); continue
            lg = logits[j].masked_fill(~m, float("-inf"))
            t = int(torch.multinomial(torch.softmax(lg, -1), 1, generator=gen))
            nxt.append(t)
            s = tok.decode([t])
            texts[j].append(s)
            letters[j] += [ord(c.upper()) - 64 for c in s if c.isalpha()]
            if len(letters[j]) == MAXL:
                done[j] = True
        if all(d or x for d, x in zip(done, dead)):
            break
        out = model(torch.tensor(nxt, device=dev)[:, None], past_key_values=past, use_cache=True)
        past, logits = out.past_key_values, out.logits[:, -1].float()
    res = []
    for j in range(B):
        if done[j]:
            res.append("".join(texts[j]).strip())
    return res, sum(dead)


@torch.no_grad()
def lm_scores(sents, bs=24):
    out = []
    pad = tok.pad_token_id if tok.pad_token_id is not None else 0
    for i in range(0, len(sents), bs):
        seqs = [ctx_ids + tok.encode(s) for s in sents[i:i + bs]]
        L = max(map(len, seqs))
        ids = torch.full((len(seqs), L), pad, dtype=torch.long)
        mask = torch.zeros((len(seqs), L), dtype=torch.long)
        for j, s in enumerate(seqs):
            ids[j, :len(s)] = torch.tensor(s)
            mask[j, :len(s)] = 1
        ids, mask = ids.to(dev), mask.to(dev)
        c0 = len(ctx_ids)
        lg = model(ids, attention_mask=mask).logits[:, c0 - 1:-1].float()   # so as posicoes da frase
        lp = torch.log_softmax(lg, -1)
        tgt = lp.gather(2, ids[:, c0:, None])[..., 0]
        out += [float(tgt[j, :len(s) - c0].sum()) for j, s in enumerate(seqs)]
        del lg, lp
    return out


# ---------------- interpretacao (direcao, polegadas) de uma frase livre
UN = "ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN TWENTY".split()
NUM = {w: i for i, w in enumerate(UN)}
FRW = {"HALF": .5, "HALVES": .5, "QUARTER": .25, "QUARTERS": .25, "EIGHTH": .125, "EIGHTHS": .125, "THIRD": 1 / 3, "THIRDS": 1 / 3}


def parse_numbers(words):
    """lista de (inicio, fim, valor) de numeros por extenso."""
    res, i = [], 0
    while i < len(words):
        w = words[i]
        if w in NUM or w in ("A", "AN") and i + 1 < len(words) and words[i + 1] in FRW:
            j, v = i, 0.0
            if w in NUM:
                v = NUM[w]; j = i + 1
                if j + 1 < len(words) and words[j] == "POINT" and words[j + 1] in NUM:
                    v += NUM[words[j + 1]] / 10; j += 2
                elif j < len(words) and words[j] in FRW and v <= 7:   # "three eighths"
                    v = v * FRW[words[j]]; j += 1
                if j + 2 < len(words) and words[j] == "AND" and words[j + 1] in ("A", "AN", "ONE") and words[j + 2] in FRW:
                    v += FRW[words[j + 2]]; j += 3
                elif j + 2 < len(words) and words[j] == "AND" and words[j + 1] in NUM and words[j + 2] in FRW:
                    v += NUM[words[j + 1]] * FRW[words[j + 2]]; j += 3
            else:
                v = FRW[words[i + 1]]; j = i + 2
            res.append((i, j, v)); i = j
        else:
            i += 1
    return res


def meaning(text):
    words = re.findall(r"[A-Z]+", text.upper().replace("O'CLOCK", "OCLOCK"))
    nums = parse_numbers(words)
    d = di = None
    kind = 0
    for k, w in enumerate(words):
        if w.startswith("RADIAN") or w in ("RAD", "RADS"):
            near = [n for n in nums if n[1] == k or n[0] == k + 1]
            if near and d is None: d = near[0][2]
        if w.startswith("INCH") or w in ("IN", "INS") and k > 0:
            near = [n for n in nums if n[1] == k or n[0] == k + 1]
            if near and di is None and (w.startswith("INCH") or near): di = near[0][2]
        if w == "OCLOCK":
            near = [n for n in nums if n[1] == k]
            if near: d, kind = near[0][2], 1
    return (d, kind, di) if d is not None and di is not None else None


if __name__ == "__main__":
    gen = torch.Generator(device=dev).manual_seed(20261201)
    t0, allp, dead = time.time(), [], 0
    src_of = {}
    for tag, cids in (("cartas", ctx_ids), ("cartas+formato", ctx2_ids)):
        got = []
        while len(got) < N // 2:
            r, dd = sample_batch(48, gen, cids)
            got += r; dead += dd
        got = got[:N // 2]
        for x in got:
            src_of.setdefault("".join(c for c in x.upper() if c.isalpha()), tag)
        nm_ = sum(1 for x in got if meaning(x))
        print(f"contexto {tag}: {len(got)} amostras, com direcao+distancia legiveis {nm_} ({time.time() - t0:.0f}s)", flush=True)
        allp += got
    uniq = {}
    for s in allp:
        key = "".join(c for c in s.upper() if c.isalpha())
        uniq.setdefault(key, s)
    print(f"amostras {len(allp)}; frases distintas (por letras) {len(uniq)}; becos sem saida {dead}")
    open("joint/qwen_free_samples.txt", "w", encoding="utf-8").write("\n".join(allp) + "\n")
    torch.cuda.empty_cache()
    # pontuacao sob o contexto das cartas: geradas + gramatica
    gram = [l.split("\t") for l in open(GRAM, encoding="utf-8") if l.strip()]
    gw = {l.split("\t")[0]: l.split("\t")[3].strip() for l in open("joint/z32_weights.tsv", encoding="utf-8").read().splitlines()[1:]}
    gen_keys = [k for k in uniq if k not in {g[0] for g in gram}]
    texts = [uniq[k] for k in gen_keys] + [gw.get(g[0], g[0]).lower() for g in gram]
    sc = lm_scores(texts)
    with open(OUT_C, "w", encoding="utf-8") as fc, open(OUT_W, "w", encoding="utf-8") as fw:
        fw.write("frase\tquad_nats\tqwen_ctx_nats\ttexto\n")
        nm = 0
        for k, s, v in zip(gen_keys, texts, sc):
            mng = meaning(s)
            fc.write(f"{k}\t{mng[0]},{mng[1]},{mng[2]}\n" if mng else f"{k}\t-1,9,-1\n")
            nm += mng is not None
            fw.write(f"{k}\t0\t{v:.4f}\t{s}\n")
        for g, s, v in zip(gram, texts[len(gen_keys):], sc[len(gen_keys):]):
            fc.write("\t".join(g) if g[-1].endswith("\n") else "\t".join(g) + "\n")
            fw.write(f"{g[0]}\t0\t{v:.4f}\t{s}\n")
    print(f"novas (fora da gramatica): {len(gen_keys)}, com direcao+distancia legiveis: {nm}")
    best = sorted(zip(sc[:len(gen_keys)], texts[:len(gen_keys)]), reverse=True)[:15]
    print("geradas com maior prob. no contexto:")
    for v, s in best:
        print(f"  {v:8.2f}  {s}")
