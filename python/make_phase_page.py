"""Gera phase.html (diagrama de transicao de fase) a partir de phase_grid.json."""
import json
from pathlib import Path

HERE = Path(__file__).parent
data = json.loads((HERE / "phase_grid.json").read_text())

page = r"""<title>Fronteira do Zodíaco</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;600&display=swap">
<style>
/* Layout: uma coluna estreita de leitura, o diagrama como peça central, tabela recolhível abaixo. */
:root {
  --bg: #fcfcfb; --fg: #0b0b0b; --muted: #52514e; --rule: #e4e3de; --panel: #f4f4f1;
  --mark: #0b0b0b; --ok: #006300;
  --s0:#cde2fb; --s1:#9ec5f4; --s2:#6da7ec; --s3:#3987e5; --s4:#256abf; --s5:#184f95; --s6:#0d366b;
  --hi-ink: #ffffff; --lo-ink: #0b0b0b;
  --sans: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "Cascadia Mono", Consolas, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg:#1a1a19; --fg:#f0efec; --muted:#c3c2b7; --rule:#383835; --panel:#232321; --mark:#f0efec; --ok:#0ca30c;
  --s0:#0d366b; --s1:#104281; --s2:#184f95; --s3:#256abf; --s4:#3987e5; --s5:#6da7ec; --s6:#b7d3f6;
  --hi-ink:#0b0b0b; --lo-ink:#f0efec; color-scheme: dark } }
:root[data-theme="dark"] {
  --bg:#1a1a19; --fg:#f0efec; --muted:#c3c2b7; --rule:#383835; --panel:#232321; --mark:#f0efec; --ok:#0ca30c;
  --s0:#0d366b; --s1:#104281; --s2:#184f95; --s3:#256abf; --s4:#3987e5; --s5:#6da7ec; --s6:#b7d3f6;
  --hi-ink:#0b0b0b; --lo-ink:#f0efec; color-scheme: dark }
body { background: var(--bg); color: var(--fg); font-family: var(--sans); font-size: 15px; line-height: 1.55; }
main { max-width: 880px; margin: 0 auto; padding-block: 32px 48px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  display: grid; gap: 20px; }
h1 { font-size: 1.7rem; margin: 0; text-wrap: balance; letter-spacing: -0.01em; }
.lede { color: var(--muted); max-width: 65ch; margin: 0; }
.controls { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.controls span { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin-right: 4px; }
button.seg { font: 600 13px var(--sans); padding: 6px 12px; border-radius: 6px; border: 1px solid var(--rule);
  background: var(--bg); color: var(--fg); cursor: pointer; }
button.seg[aria-pressed="true"] { background: var(--fg); color: var(--bg); border-color: var(--fg); }
button.seg:focus-visible { outline: 2px solid var(--s3); outline-offset: 2px; }
.chart { overflow-x: auto; position: relative; }
svg { display: block; width: 100%; min-width: 560px; height: auto; font-family: var(--mono); }
.axis text, .tick { fill: var(--muted); font-size: 11px; }
.axis-title { fill: var(--muted); font: 600 11px var(--sans); text-transform: uppercase; letter-spacing: .06em; }
.cell { stroke: var(--bg); stroke-width: 2; }
.cell:hover { stroke: var(--fg); }
.val { font-size: 11px; pointer-events: none; font-variant-numeric: tabular-nums; }
.ref line { stroke: var(--mark); stroke-width: 1.5; stroke-dasharray: 4 3; }
.ref text { fill: var(--fg); font: 600 11px var(--mono); }
.legend { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--muted); flex-wrap: wrap; }
.ramp { display: flex; height: 10px; width: 180px; border-radius: 2px; overflow: hidden; }
.ramp i { flex: 1; }
#tip { position: absolute; pointer-events: none; background: var(--fg); color: var(--bg); font: 12px var(--mono);
  padding: 6px 8px; border-radius: 4px; white-space: nowrap; transform: translate(-50%, -110%); }
.notes { display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
.note { background: var(--panel); border-radius: 8px; padding: 12px 14px; font-size: 14px; min-width: 0; }
.note b { font-family: var(--mono); }
details { border-top: 1px solid var(--rule); padding-top: 12px; }
summary { cursor: pointer; font-weight: 600; }
.tbl { overflow-x: auto; }
table { border-collapse: collapse; font: 12px var(--mono); font-variant-numeric: tabular-nums; margin-top: 10px; }
th, td { padding: 4px 10px; text-align: right; border-bottom: 1px solid var(--rule); }
th { color: var(--muted); font-weight: 600; }
.method { color: var(--muted); font-size: 13px; max-width: 65ch; margin: 0; }
</style>
<main>
  <h1>Quanto texto uma cifra homofônica precisa para ter uma só resposta</h1>
  <p class="lede">Cada célula é a taxa de sucesso do nosso solver (zsolve, modo entropia) em 10 cifras sintéticas.
  No eixo horizontal, o tamanho da cifra em letras; no vertical, quantos símbolos a chave usa. Sucesso significa
  acertar pelo menos 90% das letras. As linhas tracejadas marcam o tamanho das cifras reais do Zodíaco.</p>
  <div class="controls" role="group" aria-label="Métrica">
    <span>Métrica</span>
    <button class="seg" id="m-success" aria-pressed="true">Taxa de sucesso (≥90%)</button>
    <button class="seg" id="m-acc" aria-pressed="false">Acerto médio por letra</button>
  </div>
  <div class="legend"><span id="leg-lo">0%</span><div class="ramp" id="ramp"></div><span>100%</span></div>
  <div class="chart" id="chart"><div id="tip" hidden></div></div>
  <div class="notes">
    <div class="note"><b>Z13 · 13 letras</b><br>Fica à esquerda de toda a grade. Nem a cifra simples de 26 símbolos é resolvida com 20 letras.</div>
    <div class="note"><b>Z32 · 32 letras</b><br>Cai na coluna em que o solver falha em todas as chaves testadas.</div>
    <div class="note"><b>Z340 / Z408</b><br>Ficam na região resolvível, coerente com terem sido quebradas.</div>
  </div>
  <details>
    <summary>Tabela com os números</summary>
    <div class="tbl"><table id="tbl"></table></div>
  </details>
  <p class="method">Método: trechos aleatórios de Moby Dick (fora do corpus usado para os quadrigramas), cifrados com chaves
  homofônicas em que os símbolos extras vão para as letras mais frequentes. Solver: simulated annealing com quadrigramas
  multiplicados pela entropia, 48–200 reinícios. Um solver melhor desloca a fronteira um pouco para a esquerda,
  mas não remove a ambiguidade de textos muito curtos.</p>
</main>
<script>
const DATA = __DATA__;
const Ls = [...new Set(DATA.map(d => d.L))].sort((a, b) => a - b);
const Ss = [...new Set(DATA.map(d => d.S))].sort((a, b) => b - a);
const REFS = [{L: 32, t: "Z32"}, {L: 340, t: "Z340"}, {L: 408, t: "Z408"}];
let metric = "success";
const W = 820, H = 360, ml = 64, mr = 16, mt = 28, mb = 52;
const cw = (W - ml - mr) / Ls.length, ch = (H - mt - mb) / Ss.length;
const steps = ["--s0","--s1","--s2","--s3","--s4","--s5","--s6"];
function step(v) { return Math.min(6, Math.floor(v * 7 - 1e-9 < 0 ? 0 : v * 7 - 1e-9)); }
// posicao x de um tamanho real: interpola entre as colunas (eixo categorico ordenado)
function xOf(L) {
  for (let i = 0; i < Ls.length - 1; i++) if (L >= Ls[i] && L <= Ls[i + 1])
    return ml + cw * (i + 0.5 + (L - Ls[i]) / (Ls[i + 1] - Ls[i]));
  return L < Ls[0] ? ml + 2 : ml + cw * (Ls.length - 0.5) + Math.min(cw / 2 - 2, (L - Ls.at(-1)) / 2);
}
function render() {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Diagrama de fase: sucesso do solver por tamanho da cifra e número de símbolos");
  let h = "";
  Ss.forEach((S, r) => {
    h += `<text class="tick" x="${ml - 8}" y="${mt + r * ch + ch / 2 + 4}" text-anchor="end">${S}</text>`;
    Ls.forEach((L, c) => {
      const d = DATA.find(x => x.S === S && x.L === L);
      if (!d) return;
      const v = metric === "success" ? d.success : d.mean_acc;
      const k = step(v);
      const x = ml + c * cw, y = mt + r * ch;
      h += `<rect class="cell" data-s="${S}" data-l="${L}" x="${x}" y="${y}" width="${cw}" height="${ch}" rx="4" fill="var(${steps[k]})"/>`;
      h += `<text class="val" x="${x + cw / 2}" y="${y + ch / 2 + 4}" text-anchor="middle" fill="var(${k >= 4 ? "--hi-ink" : "--lo-ink"})">${Math.round(v * 100)}</text>`;
    });
  });
  Ls.forEach((L, c) => h += `<text class="tick" x="${ml + c * cw + cw / 2}" y="${H - mb + 16}" text-anchor="middle">${L}</text>`);
  h += `<text class="axis-title" x="${ml + (W - ml - mr) / 2}" y="${H - 10}" text-anchor="middle">tamanho da cifra (letras)</text>`;
  h += `<text class="axis-title" transform="translate(14 ${mt + (H - mt - mb) / 2}) rotate(-90)" text-anchor="middle">símbolos na chave</text>`;
  REFS.forEach(r => {
    const x = xOf(r.L);
    h += `<g class="ref"><line x1="${x}" x2="${x}" y1="${mt - 6}" y2="${H - mb + 2}"/>` +
         `<text x="${x}" y="${mt - 10}" text-anchor="middle">${r.t}</text></g>`;
  });
  svg.innerHTML = h;
  const box = document.getElementById("chart");
  box.querySelector("svg")?.remove();
  box.appendChild(svg);
  const tip = document.getElementById("tip");
  svg.querySelectorAll(".cell").forEach(el => {
    el.addEventListener("mousemove", e => {
      const d = DATA.find(x => x.S == el.dataset.s && x.L == el.dataset.l);
      const b = box.getBoundingClientRect();
      tip.textContent = `${d.L} letras · ${d.S} símbolos · sucesso ${Math.round(d.success*100)}% · acerto médio ${Math.round(d.mean_acc*100)}%`;
      tip.style.left = (e.clientX - b.left + box.scrollLeft) + "px";
      tip.style.top = (e.clientY - b.top) + "px";
      tip.hidden = false;
    });
    el.addEventListener("mouseleave", () => tip.hidden = true);
  });
}
function table() {
  let t = `<tr><th>símbolos \\ letras</th>${Ls.map(L => `<th>${L}</th>`).join("")}</tr>`;
  Ss.forEach(S => {
    t += `<tr><th>${S}</th>` + Ls.map(L => {
      const d = DATA.find(x => x.S === S && x.L === L);
      return `<td>${d ? Math.round(d.success*100) + "% / " + Math.round(d.mean_acc*100) + "%" : "–"}</td>`;
    }).join("") + "</tr>";
  });
  document.getElementById("tbl").innerHTML = t + `<caption style="caption-side:bottom;text-align:left;padding-top:6px;color:var(--muted)">sucesso (≥90%) / acerto médio</caption>`;
}
document.getElementById("ramp").innerHTML = steps.map(s => `<i style="background:var(${s})"></i>`).join("");
for (const [id, m] of [["m-success", "success"], ["m-acc", "acc"]])
  document.getElementById(id).addEventListener("click", () => {
    metric = m;
    document.querySelectorAll("button.seg").forEach(b => b.setAttribute("aria-pressed", b.id === id));
    render();
  });
render(); table();
</script>
"""
(HERE / "phase.html").write_text(page.replace("__DATA__", json.dumps(data)), encoding="utf-8")
print("phase.html gerado com", len(data), "celulas")
