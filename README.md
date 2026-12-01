# Zodiac short ciphers: Z13 and Z32

Statistical tests on the two Zodiac ciphers nobody has solved: the 13-symbol "My name is" cipher (April 1970) and the 32-symbol map cipher (June 1970).

```
Z13  AENz0K0M0[NAM
Z32  C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9
```

This repository does not claim a solution. It measures how much each cipher can reveal, checks popular readings against chance, and keeps the negative results alongside the positive ones. Every test states its null model, and the newer ones were pre-registered before any candidate was scored.

## Start here

- [docs/story.md](docs/story.md): the project told in order, dead ends included.
- [docs/findings.md](docs/findings.md): every test with its method, null, numbers, verdict and files.
- [docs/experiments.md](docs/experiments.md): how to build and run things.
- [results/LOG.md](results/LOG.md): dated log of runs.

## Headline results

- **Z32 lacks information more than it lacks search.** About 10^26 keys turn Z32 into text that scores as English as the truth would. Its unicity distance is about 43 symbols, and it has 32.
- **The Phillips 66 map's printed scale is off by about 10 percent.** The map says one inch equals 6.4 miles; the content measures 7.0 to 7.2 miles per inch (ruler and eight landmarks). Radians-and-inches solutions that use 6.4 land in the wrong place. I found no earlier public report of this; if you know one, please open an issue.
- **The crosshair on the map points straight up the paper**, not at magnetic north (2.6 degrees off vertical on one arm, level on the other).
- **"Four radians, five inches" fails** against the cipher (Bayes factor 0.35) and, at the measured scale, lands outside San Francisco.
- **A model of the Zodiac's enciphering habits works on Z408** (truth in the top 10 percent of candidates for 74 percent of held-out windows) but gives Z32 only about 1 bit.
- **Map geometry plus the cipher narrow Z32 from about 1,800 effective meanings to about 225** (3 bits). A unique answer needs 7 to 9 bits under the map hypothesis.
- **Z13 and Z32 sharing a key: retracted.** A post-hoc statistic said yes (Bayes factor about 40); a simulation-based classifier says no (about 1, or 0.05 with a small Z13 key).

## Repository layout

```
docs/       story, findings, experiment guide, pre-registrations
python/     analysis scripts (headers and printed output in Portuguese for now)
rust/       one Cargo crate per heavy computation, no dependencies
data/       inputs the project created (CC0) and pointers to third-party data
results/    output of each run, kept as produced
.github/    issue and pull request templates
```

## Run something

```sh
cd data
cargo build --release --manifest-path ../rust/z32joint/Cargo.toml
ZSKIP=1 ../rust/z32joint/target/release/z32joint run sbi/corpus.txt joint/keycounts.txt \
  joint/zodiac_pairs.txt joint/z32_cands.tsv joint/z32_weights.tsv \
  joint/enc_prior_mix.txt joint/enc_prior_408.txt joint/enc_prior_340.txt 0 1
```

Most runs need third-party inputs (book corpus, name lists, cipher transcriptions, the map scan). [data/external/README.md](data/external/README.md) lists where to get each one.

## How this was made

I run this project as a hobby. I chose the questions and decided what counted as evidence. Claude, an AI coding assistant made by Anthropic, wrote the code, ran the experiments and drafted the documentation at my direction. Two local language models (Qwen 2.5 1.5B and qwen3.5:9b) appear as experimental tools in the language-model tests. Check the numbers yourself; that is what the scripts are for.

## Contribute

New hypotheses are welcome if they come with a null model. Open an issue with the **New test** template before you run anything, so the plan carries a date. See [CONTRIBUTING.md](CONTRIBUTING.md).

Good first tasks:

- Translate script headers and printed output from Portuguese to English.
- Measure the physical Phillips 66 map if you own one (inset width, scale bar length).
- Rerun any result in `results/` and report differences.

## License

Code: MIT ([LICENSE](LICENSE)). Documentation: CC BY 4.0 ([LICENSE-docs.md](LICENSE-docs.md)). Data created by the project: CC0 1.0 ([data/README.md](data/README.md)). Third-party material keeps its own license and is not stored here.
