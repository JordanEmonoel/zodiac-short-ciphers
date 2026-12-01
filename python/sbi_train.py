"""Classificador mesma chave x chave diferente (truque da razao de verossimilhanca).

Entrada: registros de 49 bytes do sbisim (13 + 32 simbolos, rotulo, c, e, N).
Cada posicao vira: id canonico (posicao da 1a ocorrencia do simbolo no par concatenado -> codifica as igualdades
dentro e ENTRE as cifras), id do desenho no repertorio (popularidade), posicao e segmento (13 ou 32).
Modelo: transformer pequeno; saida = logit. Com classes balanceadas, logit ~ log razao de verossimilhanca.

Uso: python sbi_train.py <treino.bin> <real.bin> <saida_prefixo> [epocas]
  real.bin: pares reais (rotulo 0/1) + o par Z13xZ32 (rotulo 2) no fim.
"""
import sys, time
import numpy as np
import torch, torch.nn as nn

REC, L = 49, 45


def load(path):
    b = np.fromfile(path, np.uint8)
    b = b[: len(b) // REC * REC].reshape(-1, REC)
    return b[:, :L].astype(np.int64), b[:, L].astype(np.int64)


def canon(x):
    n = len(x)
    first = np.full((n, 80), 99, np.int8)
    rows = np.arange(n)
    for j in range(L):
        s = x[:, j]
        m = first[rows, s] == 99
        first[rows[m], s[m]] = j
    return first[rows[:, None], x].astype(np.int64)


class Net(nn.Module):
    def __init__(self, d=96, layers=4, heads=4):
        super().__init__()
        self.can = nn.Embedding(L, d)
        self.sym = nn.Embedding(256, d)
        self.pos = nn.Embedding(L, d)
        self.seg = nn.Embedding(2, d)
        enc = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout=0.0, batch_first=True, norm_first=True)
        self.tr = nn.TransformerEncoder(enc, layers)
        self.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1))
        self.register_buffer("p", torch.arange(L))
        self.register_buffer("g", (torch.arange(L) >= 13).long())

    def forward(self, xs, xc):
        h = self.can(xc) + self.sym(xs) + self.pos(self.p) + self.seg(self.g)
        return self.out(self.tr(h).mean(1)).squeeze(-1)


def logits(net, xs, xc, dev, bs=8192):
    net.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(xs), bs):
            out.append(net(torch.as_tensor(xs[i:i + bs], device=dev), torch.as_tensor(xc[i:i + bs], device=dev)).float().cpu())
    return torch.cat(out).numpy()


def main():
    tr_path, real_path, pref = sys.argv[1:4]
    epochs = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    xs, y = load(tr_path)
    # balancear classes (a taxa de aceitacao difere; o fator da aceitacao entra separado)
    i0, i1 = np.nonzero(y == 0)[0], np.nonzero(y == 1)[0]
    k = min(len(i0), len(i1))
    rng = np.random.default_rng(0)
    idx = rng.permutation(np.concatenate([rng.choice(i0, k, False), rng.choice(i1, k, False)]))
    xs, y = xs[idx], y[idx]
    xc = canon(xs)
    nva = max(2000, len(xs) // 10)
    print(f"{tr_path}: {len(xs):,} pares balanceados ({k:,} por classe); validacao simulada {nva:,}; dispositivo {dev}")
    Xs, Xc, Y = (torch.as_tensor(a) for a in (xs, xc, y.astype(np.float32)))
    net = Net().to(dev)
    opt = torch.optim.AdamW(net.parameters(), 3e-4, weight_decay=0.01)
    steps = epochs * ((len(xs) - nva) // 1024)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, 1e-3, total_steps=steps)
    lossf = nn.BCEWithLogitsLoss()
    t0 = time.time()
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(len(xs) - nva) + nva
        for i in range(0, len(perm) - 1023, 1024):
            b = perm[i:i + 1024]
            loss = lossf(net(Xs[b].to(dev), Xc[b].to(dev)), Y[b].to(dev))
            opt.zero_grad(); loss.backward(); opt.step(); sch.step()
        lv = logits(net, xs[:nva], xc[:nva], dev)
        acc = ((lv > 0) == (y[:nva] == 1)).mean()
        bce = float(lossf(torch.as_tensor(lv), torch.as_tensor(y[:nva], dtype=torch.float32)))
        print(f"  epoca {ep + 1}: validacao simulada acerto {acc:.3f}  perda {bce:.4f} (acaso 0.6931)  {time.time() - t0:.0f}s")
    torch.save(net.state_dict(), pref + ".pt")

    # calibracao no simulado: fator de Bayes empirico por faixa de logit
    lv = logits(net, xs[:nva], xc[:nva], dev)
    rs, ry = load(real_path)
    rc = canon(rs)
    rl = logits(net, rs, rc, dev)
    zl = rl[ry == 2]
    m = ry < 2
    for name, lab in (("pares reais mesma chave (Z408xZ408, Z340xZ340)", 1), ("pares reais chave diferente (Z408xZ340)", 0)):
        v = rl[m][ry[m] == lab]
        print(f"  {name}: logit medio {v.mean():+.2f}, fracao classificada 'mesma' {(v > 0).mean():.3f}")
    auc = (rl[m][ry[m] == 1][:, None] > rl[m][ry[m] == 0][None, :2000]).mean()
    print(f"  AUC nos pares reais: {auc:.3f}")
    z = float(zl[0])
    lo, hi = z - 0.25, z + 0.25
    sim_same = ((lv > lo) & (lv < hi) & (y[:nva] == 1)).sum(); sim_diff = ((lv > lo) & (lv < hi) & (y[:nva] == 0)).sum()
    print(f"\n  Z13xZ32: logit {z:+.3f} -> razao de verossimilhanca exp(logit) = {np.exp(z):.2f}")
    print(f"  checagem empirica (simulados com logit em {lo:+.2f}..{hi:+.2f}): mesma {sim_same}, diferente {sim_diff}"
          f" -> razao {sim_same / max(sim_diff, 1):.2f}")
    print(f"  percentil do Z13xZ32 entre simulados 'chave diferente': {(lv[y[:nva] == 0] < z).mean():.4f}; "
          f"entre 'mesma chave': {(lv[y[:nva] == 1] < z).mean():.4f}")


if __name__ == "__main__":
    main()
