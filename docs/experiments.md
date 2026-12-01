# Running the experiments

## Setup

- Rust (stable; tested with 1.100). The crates have no dependencies. Build one with `cargo build --release --manifest-path rust/<crate>/Cargo.toml`.
- Python 3.12 with the packages in [`../requirements.txt`](../requirements.txt). Only the language-model scripts need `torch` and `transformers`, and they want a GPU (tested on an 8 GB RTX 4060).
- [Ollama](https://ollama.com) with `qwen3.5:9b`, only for `llm_templates.py`.
- Third-party inputs: fetch them as described in [`../data/external/README.md`](../data/external/README.md).

Run every command from inside `data/`. The scripts read and write paths relative to the current folder (`joint/...`, `sbi/...`, `mapwork/...`), so the outputs land next to the inputs they came from. Example:

```sh
cd data
cargo build --release --manifest-path ../rust/z32joint/Cargo.toml
ZSKIP=1 ../rust/z32joint/target/release/z32joint run sbi/corpus.txt joint/keycounts.txt \
  joint/zodiac_pairs.txt joint/z32_cands.tsv joint/z32_weights.tsv \
  joint/enc_prior_mix.txt joint/enc_prior_408.txt joint/enc_prior_340.txt 0 1
```

Each script and each `main.rs` opens with a header (in Portuguese) that states its purpose, its inputs and its usage line. The table below gives the English one-liners.

## Python scripts (`python/`)

| Script | What it does |
|---|---|
| `zodiac_solver.py` | Homophonic solver (simulated annealing, quadgrams); `build` makes `quadgrams.npy` from a corpus |
| `az_compare.py` | Makes synthetic ciphers and compares the project's Rust solver with AZdecrypt |
| `effort_test.py` | Asks whether Z32 lacks search or lacks information |
| `dos_run.py` | Density of states: how many keys score as well as the truth (drives `rust/dos`) |
| `phase_grid.py`, `make_phase_page.py` | Solver success vs cipher length and symbol count, rendered to `results/phase.html` |
| `test_known.py` | Validates the methods on the solved Z408 and Z340 |
| `rank_experiment.py`, `lm_search.py` | Language-model re-ranking and LM-guided search on synthetic short ciphers |
| `z13_analysis.py` | Z13: English windows, name base rates, suspect forms (you supply the suspect list, see below) |
| `z13_errors.py`, `z13_errors2.py` | Z13 with one or two enciphering errors of several kinds |
| `sf_names.py` | Z13 against a 1974 San Francisco directory (data not included, see below) |
| `kinship.py` | First Z13/Z32 kinship statistic (retracted, kept for the record) |
| `sbi_train.py` | Classifier for the simulation-based kinship test (data from `rust/sbisim`) |
| `key_reuse.py` | Did Z32 or Z13 reuse the Z408 or Z340 key? |
| `cycles.py`, `cycles_z340w.py` | Homophone cycling in Z408 and Z340 |
| `behavior_ceiling.py` | Upper bound on bits from modelling the Zodiac's habits |
| `z32_grammar.py` | Radians-and-inches grammar against Z32's repeats |
| `z32_places.py` | Pre-chosen places converted to radians and inches, tested against Z32 |
| `encipherer_fit.py` | Fits the encipherer model (cycling, repeats, errors) on Z408 and Z340 |
| `lm_weights.py` | Phrase priors (quadgram and Qwen) for Z32 candidates |
| `qwen_constrained.py` | Qwen generation under token masks that enforce Z32's repeats |
| `llm_templates.py` | qwen3.5:9b writes phrase templates; the script fills in the numbers |
| `merge_score.py` | Merges candidates from all sources and scores them the same way |
| `ext_targets.py` | Scores external targets (published readings, places) with the joint model |
| `onpaper.py` | Keeps candidate points that fall on the paper of the map |
| `landsea.py` | Keeps candidate points that fall on land, using the map's own colours |
| `map_measure/*.py` | Crosshair, circle, frame and scale measurements on the map scan; water mask |

## Rust crates (`rust/`)

| Crate | What it does |
|---|---|
| `zsolve` | Fast homophonic solver used in A1 and A2 |
| `dos` | Wang-Landau density-of-states estimator |
| `ciphermap` | Simulates 16 cipher families; unicity distances |
| `goodturing` | Key-size likelihood for Z13 and Z32 |
| `transcr` | Transcription sensitivity (variants, merges, splits) |
| `kin`, `sbisim` | Kinship statistic and the simulator for the simulation-based test |
| `jointsearch`, `zodjoint` | Joint Z13/Z32 searches over names and Zodiac vocabulary |
| `z13slang`, `z13suspects` | Slang and suspect tests for Z13 |
| `z32joint` | The joint model: validation on Z408/Z340 and scoring of Z32 candidates. `ZMI` sets miles per inch (default 7.1), `ZSKIP=1` skips validation, `ZDUMP=prefix` writes per-meaning posteriors |

## Data kept out on purpose

- **Suspect lists.** The tests on suspects named in the press found nothing, and this repository does not publish a list that ties named people to a murder case. To rerun, write your own list in the format `P: full name`, `F: first names`, `M: middle names`, `L: surnames` and point the `ZSUSPECTS` environment variable at it (Python), or pass it to `rust/z13suspects`.
- **Name examples.** Several result files listed real-looking names that happen to fit Z13's pattern. Those files stay out; [findings.md](findings.md) reports only the aggregate rates.
- **The 1974 San Francisco directory** used by `sf_names.py` lists private individuals. Fetch it yourself if you want to rerun that test.
