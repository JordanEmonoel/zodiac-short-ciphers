# Findings

Each entry gives the question, the method, the chance model, the result, and the verdict. "Supported" means the result beat its null model by a margin fixed before looking. Result files live in [`../results/`](../results/) and their text is in Portuguese for now (translating them is an open task).

Status words: **holds** (survived every check run so far), **negative** (no signal beyond chance), **retracted** (reported here first, then a better test killed it), **new** (no earlier public report found; tell us if you know one).

## A. How far can a solver go?

| # | Question | Method and null | Result | Verdict | Files |
|---|---|---|---|---|---|
| A1 | Is the project's solver competitive? | Rust homophonic solver vs AZdecrypt on 112 synthetic ciphers (54 and 63 symbols, lengths 32 to 340) | Similar accuracy. At length 32: 5 to 14% of letters, 0 solved. Most cases solved from about 175 to 225 symbols | holds | `rust/zsolve`, `python/az_compare.py`, `results/az_compare_out.txt` |
| A2 | Does more search help at length 32? | Short, medium and long search on 10 synthetic 32-symbol ciphers | Longer search finds wrong text that outscores the truth in 10 of 10 cases | holds | `python/effort_test.py`, `results/effort_results.txt` |
| A3 | How many keys look like English for Z32? | Density-of-states estimate with Wang-Landau sampling, validated by exact counts on tiny cases | About 10^26 keys score at least as well as typical true 32-letter text | holds | `rust/dos`, `python/dos_run.py`, `results/dos_out.txt` |
| A4 | Unicity distance | Key entropy vs English redundancy (3.2 bits per letter) | Z32 homophonic key about 136 bits, unicity about 43 symbols (Z32 has 32). Z13 under simple substitution: unicity about 11 | holds | `rust/ciphermap`, `results/ciphermap_unicity.txt` |
| A5 | Upper bound from modelling the Zodiac's habits | Best case gain from a perfect behaviour model on English rivals that respect Z32's repeats | At most about 8 bits; Z32 needs about 86 | holds | `python/behavior_ceiling.py`, `results/behavior_ceiling_out.txt` |

## B. Z13

| # | Question | Method and null | Result | Verdict | Files |
|---|---|---|---|---|---|
| B1 | How unusual is Z13's repeat pattern? | 8 distinct symbols in 13; compare every 13-window of Z408 and Z340 | Never seen in either cipher. Reported earlier by others (2021 forum thread, winchxyz repo) | holds, not new | `python/z13_analysis.py` |
| B2 | Does an English phrase fit? | All 13-letter windows of a book corpus | 0 of 63,898 fit | negative | `python/z13_analysis.py` |
| B3 | Does a man's name fit? | US census surnames and SSA first names, men born 1920 to 1950, with 0 or 1 enciphering errors | Exact fit: about 1 in 11 million name combinations. With one error: 1 in 40,000 to 1 in 5 million depending on the error type. No named suspect fits | negative | `python/z13_errors.py`, `python/z13_errors2.py` |
| B4 | Slang, nicknames, Zodiac's own vocabulary | Strict and loose models with matched control word lists | At chance in every family | negative | `rust/z13slang`, `rust/zodjoint`, `results/z13slang_out.txt`, `results/zodjoint_out.txt` |
| B5 | Which cipher families fit Z13? | Simulate 16 families; probability of 8 or fewer distinct symbols | Simple substitution, transposition and Vigenère fit; Zodiac-style homophonic does not | holds | `rust/ciphermap`, `results/ciphermap_out.txt` |
| B6 | Key size behind Z13 | Likelihood over key sizes 26 to 90, 2.4 million simulations, Zodiac-style cycling | 90% interval 26 to 35 symbols, Bayes factor about 180 against a Zodiac-size key. With lazy homophone choice the factor drops to 1.8 | holds, model-dependent | `rust/goodturing`, `results/goodturing_out.txt` |
| B7 | Robust to transcription? | Every documented variant and every single-symbol merge or split | Holds, except when the three circled glyphs count as three different symbols (then 10 distinct, 1.9% of Zodiac windows) | holds with one caveat | `rust/transcr`, `results/transcr_out.txt` |

## C. Do Z13 and Z32 share a key?

| # | Question | Method and null | Result | Verdict | Files |
|---|---|---|---|---|---|
| C1 | Shared symbols and neighbour pairs | Statistic chosen after looking at the data | Bayes factor 38 to 40 | **retracted** | `python/kinship.py`, `results/kinship_out.txt` |
| C2 | Same question, done right | Rust simulator plus PyTorch classifier (simulation-based inference); classifier AUC 0.8 on real Z408/Z340 pairs | Bayes factor about 1 with large keys, about 0.05 if Z13 used a small key | negative | `rust/sbisim`, `python/sbi_train.py`, `results/sbi/RESUMO.txt` |
| C3 | Did Z32 reuse the Z408 or Z340 key? | Symbols shared by both keys vs random relabelling | 5 of 47 shared symbols map to the same letter; p = 0.16 | negative | `python/key_reuse.py`, `results/key_reuse_out.txt` |

## D. Z32 as radians and inches

| # | Question | Method and null | Result | Verdict | Files |
|---|---|---|---|---|---|
| D1 | Do radian phrases fit Z32 better than chance? | Grammar of 943,093 phrases (3,333 direction and distance pairs) vs random patterns with the same repeat structure | 371 fit; random patterns fit a median of 174; p = 0.14 | negative | `python/z32_grammar.py`, `results/z32_grammar_out.txt` |
| D2 | Do they point at Zodiac crime scenes? | Five attack sites plus Ingleside police station vs the same sites rotated around Mount Diablo | p = 0.57 for fits, p = 0.43 for sites hit; power only 6% | negative, low power | `python/z32_places.py`, `results/z32_places_out.txt` |
| D3 | How did the Zodiac pick homophones? | Fit cycling rate c and repeat rate s on Z408 and Z340 | Z408: c = 0.65, s = 0. Z340 in written order: c = 0.36, s = 0. Error rate in Z408 about 2% | holds | `python/encipherer_fit.py`, `results/encipherer_fit_out.txt` |
| D4 | Joint model (cipher likelihood times phrase prior) | Exact per-letter likelihood; tested on held-out windows of real Z408 and Z340 and on simulations | Z408: +2.6 bits, truth in top 10% in 74% of windows. Z340: no gain. Calibration passes (KS 0.028) | holds on Z408 | `rust/z32joint`, `results/z32joint_out.txt` |
| D5 | Joint model on Z32 | Same, on all grammar candidates | About 1.1 bits on meanings. Top 20 meanings share 0 to 2 entries across three phrase priors | negative | `results/z32joint_out.txt` |
| D6 | Published "four radians, five inches" reading | Pre-existing external target scored by the joint model | Bayes factor 0.35 | negative | `python/ext_targets.py`, `results/ext_targets_71_out.txt` |

## E. Language models

| # | Question | Method and null | Result | Verdict | Files |
|---|---|---|---|---|---|
| E1 | Can an LLM pick the truth from candidates? | Qwen 2.5 1.5B re-ranking solver output on synthetic ciphers | Truth ranks first in most cases when present | holds | `python/rank_experiment.py`, `python/lm_search.py`, `results/rank_results.txt` |
| E2 | Can it generate the truth? | Same model as the search engine | The search reached the truth in none of the test cases; re-ranking cannot recover what the search misses | negative | `results/lm_results.txt` |
| E3 | Constrained generation for Z32 | Token masks enforcing Z32's repeats, 4,800 samples | 3 samples contain a legible direction and distance | negative | `python/qwen_constrained.py`, `results/qwen_constrained_out.txt` |
| E4 | LLM-written templates | qwen3.5:9b wrote 347 templates, expanded to 8,141 phrases of 32 letters | 0 fit Z32 (about 2 expected by chance) | negative | `python/llm_templates.py` |

## F. The map

| # | Question | Method and null | Result | Verdict | Files |
|---|---|---|---|---|---|
| F1 | Did the Zodiac rotate the crosshair to magnetic north? | Pre-registered: clue if within 3 degrees of 16.9 | Vertical arm leans 2.6 degrees from the paper's vertical; horizontal arm level | negative | `python/map_measure/`, `results/map_measure_out.txt`, [preregistration](preregistration/2026-12-01-map-measurement.md) |
| F2 | Is the circle a round number of inches or miles? | Pre-registered: whole number within 5% | Radius about 0.30 inches of paper, about 2.1 miles on the ground | negative | same |
| F3 | Is the printed scale right? | Eight landmarks on the scan; ruler photo of a full copy of the map | Scale bar matches its own text on paper (1.23 in for 8 mi), but the map content sits at about 7.0 to 7.2 miles per inch, not 6.4. True north sits 4 to 5 degrees clockwise of the paper's vertical | **new** | `results/map_measure_out.txt` |
| F4 | Geography as a filter | Candidate points must fall on the paper and on land (map's own colours) | 1,788 effective meanings drop to 225: paper 1.9 bits, land 0.2, cipher 0.9. About 3 bits in total; 4 to 6 still missing | holds | `python/onpaper.py`, `python/landsea.py`, `results/landsea_71_out.txt` |

## G. Approaches that did not help

- Good-Turing and Chao1 estimates of key size at n = 13 or 32 (biased and too noisy).
- Scoring Z32 phrases with a quadgram or LLM prior inside the joint model: the prior decides the ranking and the cipher adds about 1 bit.
- Asking an LLM to score its own generated phrases in context: it favours its own output.
