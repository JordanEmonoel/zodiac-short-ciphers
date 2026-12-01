"""LLM como gerador de MODELOS de frase: o qwen3.5:9b (Ollama, local) escreve jeitos de dar a instrucao com
lacunas {R} (radianos) e {I} (polegadas); nos preenchemos com numeros por extenso, ficamos com as de 32 letras que
respeitam as repeticoes do Z32. Cobre redacoes que a gramatica feita a mao nao tinha.
PRE-REGISTRADO: prompt abaixo, 8 rodadas (temperatura 0.9, sementes 1..8), modelos validos = com {R} e {I} uma vez cada.
Uso: python -I llm_templates.py <saida_modelos.txt> <saida_cands.tsv>
"""
import json, re, sys, urllib.request
from collections import defaultdict

PROMPT = """The Zodiac killer sent a map with his crosshair on Mount Diablo and a 32-letter code. He later wrote:
"The Mt. Diablo Code concerns Radians & # inches along the radians." The code tells where a bomb is buried.
Write 40 different short ways the hidden message itself could be worded. Each must contain exactly one number of
radians written as {R} and exactly one number of inches written as {I} (the numbers will be spelled out in words).
Vary the wording: terse or full sentences, any word order, with or without words like bomb, dig, buried, from,
along, out, Diablo, map. One per line, no numbering, no quotes, no explanations."""
# v2 (apos a v1 falhar tecnicamente: chaves omitidas e frases longas demais para 32 letras)
PROMPT2 = PROMPT.replace("Write 40 different short ways", "Write 40 different VERY SHORT ways (at most 7 words per line, counting the two numbers; the whole message has only 32 letters)")

UN = "ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN TWENTY".split()


def fracs():
    v = [("", 0), ("AND A HALF", .5), ("AND ONE HALF", .5), ("AND A QUARTER", .25), ("AND ONE QUARTER", .25),
         ("AND THREE QUARTERS", .75), ("AND AN EIGHTH", .125), ("AND ONE EIGHTH", .125)]
    v += [(f"AND {UN[k]} EIGHTHS", k / 8) for k in (3, 5, 7)]
    v += [(f"POINT {UN[d]}", d / 10) for d in range(1, 10)]
    return v


def numbers(maxn, frac_upto):
    out = [("A HALF", .5), ("ONE HALF", .5), ("HALF", .5), ("A QUARTER", .25), ("THREE QUARTERS", .75),
           ("THREE EIGHTHS", .375), ("FIVE EIGHTHS", .625), ("SEVEN EIGHTHS", .875), ("ONE EIGHTH", .125)]
    for n in range(maxn + 1):
        for s, v in fracs():
            if (n == 0 and s) or (n > frac_upto and s):
                continue
            out.append(((UN[n] + " " + s).strip(), n + v))
    return out


def letters(s):
    return "".join(c for c in s.upper() if c.isalpha())


def ask(seed, prompt=PROMPT):
    body = json.dumps({"model": "qwen3.5:9b", "prompt": prompt, "stream": False, "think": False,
                       "options": {"temperature": 0.9, "seed": seed, "num_predict": 1500}}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", body, {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())["response"]


if __name__ == "__main__":
    out_t, out_c = sys.argv[1], sys.argv[2]
    temps = set()
    for prompt in (PROMPT, PROMPT2):
        for seed in range(1, 9):
            for line in ask(seed, prompt).splitlines():
                t = line.strip().strip("-*•").strip().strip('"').strip()
                t = re.sub(r"\bR\b", "{R}", t.replace("{R}", "R"))  # o modelo as vezes omite as chaves
                t = t.replace("{I}", "I")
                t = re.sub(r"\bI\b(?=\s+inch)|(?<=inch\s)I\b|(?<=inches\s)I\b", "{I}", t, flags=re.I)
                if t.count("{R}") == 1 and t.count("{I}") == 1 and len(t) < 120:
                    temps.add(re.sub(r"\s+", " ", t))
            print(f"rodada {seed}: modelos validos acumulados {len(temps)}", flush=True)
    temps = sorted(temps)
    open(out_t, "w", encoding="utf-8").write("\n".join(temps) + "\n")
    R = [(s, v) for s, v in numbers(12, 6) if v <= 12]
    I = [(s, v) for s, v in numbers(20, 20) if 0 < v <= 20]
    Rl, Il = defaultdict(list), defaultdict(list)
    for s, v in R: Rl[len(letters(s))].append((s, v))
    for s, v in I: Il[len(letters(s))].append((s, v))
    PAIRS = [(0, 25), (1, 31), (5, 13)]
    cands, total = {}, 0
    for t in temps:
        fixed = len(letters(t.replace("{R}", "").replace("{I}", "")))
        for lr, rs in Rl.items():
            li = 32 - fixed - lr
            for rs_, rv in rs:
                for is_, iv in Il.get(li, []):
                    txt = t.replace("{R}", rs_.lower()).replace("{I}", is_.lower())
                    k = letters(txt)
                    total += 1
                    if len(k) == 32 and all(k[a] == k[b] for a, b in PAIRS):
                        cands.setdefault(k, (txt, rv, iv))
    with open(out_c, "w", encoding="utf-8") as f:
        for k, (txt, rv, iv) in sorted(cands.items()):
            f.write(f"{k}\t{rv},0,{iv}\t{txt}\n")
    print(f"modelos {len(temps)}; frases de 32 letras geradas {total}; encaixam no Z32 {len(cands)}")
