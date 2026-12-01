# Run log

One line per experiment, oldest first. Add a line for every run you report, including failures and reruns. Columns: date, test id from [findings.md](../docs/findings.md), what ran, outcome, output file.

| Date | Test | Run | Outcome | Output |
|---|---|---|---|---|
| 2026-11-30 | E1, E2 | Qwen re-ranking and LM-guided search on synthetic ciphers | Re-ranks well, cannot generate the truth | `rank_results.txt`, `lm_results.txt` |
| 2026-11-30 | B2, B3 | Z13 English windows and name base rates, 0 to 1 errors | Chance level | (name examples withheld) `z13_errors_phrases.txt` |
| 2026-11-30 | A2 | Search-effort test, 10 synthetic ciphers per length | Wrong text outscores truth at length 32 | `effort_results.txt` |
| 2026-11-30 | A1 | Solver vs AZdecrypt on 112 synthetic ciphers | Comparable accuracy; 0 solves at length 32 | `az_compare_out.txt`, `az_zsolve_out.txt` |
| 2026-11-30 | A3 | Density of states for Z32 and synthetic ciphers | About 10^26 English-scoring keys for Z32 | `dos_out.txt`, `dos_val_*.txt` |
| 2026-12-01 | B3 | Z13 against a 1974 San Francisco directory | Chance level (output withheld: lists names) | none |
| 2026-12-01 | D1 | Radians grammar vs random patterns | p = 0.14 | `z32_grammar_out.txt` |
| 2026-12-01 | D2 | Crime-scene places, rotation null | p = 0.57, power 6% | `z32_places_out.txt` |
| 2026-12-01 | C3 | Key reuse from Z408/Z340 | p = 0.16 | `key_reuse_out.txt` |
| 2026-12-01 | D3 | Homophone cycling in Z408 and Z340 | Strong in Z408, weaker in Z340 | `cycles_out.txt` |
| 2026-12-01 | A5 | Behaviour-model ceiling | At most about 8 bits | `behavior_ceiling_out.txt` |
| 2026-12-01 | C1 | Kinship statistic (post-hoc) | BF 38 to 40, later retracted | `kinship_out.txt`, `kinship_rust_out.txt` |
| 2026-12-01 | B4 | Joint Z13/Z32 searches: names, Zodiac vocabulary, slang | Chance level | `zodjoint_out.txt`, `z13slang_out.txt` |
| 2026-12-01 | B3 | Suspects named in the press, 0 to 1 errors | No fit (output withheld: lists names) | none |
| 2026-12-01 | C2 | Simulation-based kinship test | BF about 1 or 0.05 | `sbi/RESUMO.txt`, `sbi/train_*_out.txt` |
| 2026-12-01 | A4, B5 | Cipher-family map and unicity | Z32 homophonic, unicity about 43 | `ciphermap_out.txt`, `ciphermap_unicity.txt` |
| 2026-12-01 | B6 | Key-size likelihood | Z13 small key under normal cycling | `goodturing_out.txt` |
| 2026-12-01 | B7 | Transcription sensitivity | Robust except three-distinct-circles reading | `transcr_out.txt`, `transcr_slang_out.txt` |
| 2026-12-01 | D3 | Encipherer fit (c, s, error rate) | c = 0.65 / 0.36, s = 0 | `encipherer_fit_out.txt` |
| 2026-12-01 | D4, D5 | Joint model, validation and Z32 | +2.6 bits on Z408; about 1 bit on Z32 | `z32joint_out.txt` |
| 2026-12-01 | E3 | Constrained Qwen generation | 3 of 4,800 legible | `qwen_constrained_out.txt` |
| 2026-12-01 | E4 | qwen3.5:9b templates | 0 of 8,141 fit | (printed only) |
| 2026-12-01 | D5 | Joint model on all candidate sources | Prior dominates | `z32joint_all_out.txt` |
| 2026-12-01 | D6 | External targets (4 rad / 5 in, Ingleside, San Francisco) | BF 0.35, 1.4, 0.6 at 6.4 mi/in | `ext_targets_out.txt` |
| 2026-12-01 | F1, F2 | Map drawing measurements (pre-registered) | No clue | `map_measure_out.txt` |
| 2026-12-01 | F3 | Scale check with ruler photo | 7.0 to 7.2 mi/in, not 6.4 | `map_measure_out.txt` |
| 2026-12-01 | D5, D6 | Joint model and targets at 7.1 mi/in | Cipher part unchanged; targets still unsupported | `z32joint_71_out.txt`, `ext_targets_71_out.txt`, `ext_targets_paper_out.txt` |
| 2026-12-01 | F4 | On-paper and land filters | About 3 bits in total | `onpaper_*_out.txt`, `landsea_*_out.txt` |
