# Third-party inputs

This repository does not redistribute these. Download them yourself, check each license, and place them at the paths shown (relative to `data/`).

| What | Where to get it | Put it at | Used by |
|---|---|---|---|
| Cipher transcriptions with keys (`z408.json`, `z340.json`, `z32.json`, `z13.json`) | [winchxyz/zodiac-z13-z32](https://github.com/winchxyz/zodiac-z13-z32) | `external/winchxyz/` | `encipherer_fit.py` (or set `ZWX`), `key_reuse.py`, `cycles.py`, `behavior_ceiling.py` |
| `Ciphers.txt` transcriptions | David Oranchak's zodiac-killer-ciphers project | any folder, passed as an argument | `test_known.py` |
| English book corpus (`sbi/corpus.txt`, about 2.6 million letters) | Public-domain books from [Project Gutenberg](https://www.gutenberg.org), letters only, uppercased | `sbi/corpus.txt` | Most Rust crates, `zodiac_solver.py build` |
| Book files `1342-0.txt`, `1661-0.txt`, `2701-0.txt` | Project Gutenberg | a folder passed to `z13_analysis.py` | `z13_analysis.py` |
| US first names | [SSA baby names](https://www.ssa.gov/oact/babynames/limits.html) as `babynames.csv` | a names folder passed as an argument | `z13_analysis.py`, `z13_errors*.py` |
| US surnames | [Census 2010 surnames](https://www.census.gov/topics/population/genealogy/data/2010_surnames.html) as `surnames.csv` | same names folder | same |
| German word list `g5_wortschatz.txt` | Leipzig Wortschatz corpora (check their license) | `g5_wortschatz.txt` | `dos_run.py` (language control) |
| English word list `words.txt` | Any frequency-ranked English list | next to the scripts in `python/` | `rank_experiment.py`, `z13_*.py` |
| Map scan and the clean inset | [zodiackillerfacts.com, "The Mt. Diablo Map"](https://zodiackillerfacts.com/The%20Mt.%20Diablo%20Map.htm): `Zodiac MAP June 26 1970 LARGE.jpg` and `Phillips 66 Map Mt. Diablo Map INSET LARGE.jpg` | `mapimg/zodiac_map.jpg`, `mapimg/inset_clean.jpg` | `python/map_measure/*.py` |
| Ruler photo of a full Phillips 66 map | Same site, `Phillips 66 Map - FRONT large.jpg` (photo by Ed Neil) | view only; measured in a browser | F3 in findings |
| Qwen 2.5 1.5B weights | `Qwen/Qwen2.5-1.5B` on Hugging Face | Hugging Face cache | `lm_*.py`, `rank_experiment.py`, `qwen_constrained.py` |

The map images belong to their owners. Do not commit them; the measurements in `results/map_measure_out.txt` are enough to check the numbers.
