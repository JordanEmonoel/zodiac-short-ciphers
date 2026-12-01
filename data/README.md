# Data

Everything in this folder that the project created is released under CC0 1.0 (public domain dedication). Third-party material is not stored here; [`external/README.md`](external/README.md) says where to get it.

| Path | What it is | Origin |
|---|---|---|
| `joint/zodiac_pairs.txt` | Z408 and Z340 ciphertext with plaintext, aligned in written order | Built from public transcriptions (see `external/`) |
| `joint/keycounts.txt` | Homophones per letter in the Z408 and Z340 keys | Derived from the same |
| `joint/enc_prior_*.txt` | Posterior grid for the encipherer model (cycling c, repeat s) | Output of `python/encipherer_fit.py` |
| `joint/z_text.txt`, `z_vocab.txt`, `z_bigrams.txt`, `z_trigrams.txt` | Text and vocabulary of the Zodiac's letters | Transcribed letters (public record) |
| `joint/first.txt`, `last.txt`, `nick.txt` | First names, surnames and nicknames | US Social Security first names and US Census 2010 surnames (US government works, public domain) |
| `joint/words.txt` | Word list used by the joint searches | Derived from the book corpus |
| `joint/z32_radianos.txt`, `z32_ingles.txt` | Radian phrases and English windows that fit Z32's repeats | Outputs of the grammar and corpus scans |
| `joint/z32_cands*.tsv` | Z32 candidates (letters, then direction, kind, inches) from the grammar, the LLMs, and both merged | `rust/z32joint cands`, `python/qwen_constrained.py`, `python/merge_score.py` |
| `joint/z32_weights*.tsv` | Phrase priors for those candidates | `python/lm_weights.py`, `python/merge_score.py` |
| `joint/z32_meanings*.tsv` | Posterior and prior per meaning (`71` = 7.1 miles per inch run; the cipher part matches the 6.4 run) | `rust/z32joint` with `ZDUMP` |
| `joint/qwen_free_samples.txt`, `z32_templates.txt` | Raw LLM outputs | Qwen 2.5 1.5B and qwen3.5:9b |
| `sbi/ciphers.txt`, `sbi/repertoire.txt` | Cipher strings and symbol repertoire for the simulators | Built for this project |
| `slang/` | Slang list, control list, affixes for the Z13 slang test | Compiled for this project |
| `synth_*.txt`, `az_*.json`, `az_batch.txt` | Synthetic ciphers with known answers, and solver outputs | `python/az_compare.py` |
| `effort_results*.json`, `dos_results.json`, `phase_grid.json` | Raw numbers behind A2, A3 and the phase diagram | The matching scripts |
| `unseen_sentences.txt`, `kin_input.txt`, `z340_big.txt` | Test sentences, kinship inputs, a Z340 variant | Built for this project |

Files the scripts create and you should not commit: `quadgrams.npy`/`.bin`, the `sbi/*.bin` simulation batches, `sbi/*.pt` model weights, `mapwork/` and `mapimg/`. The `.gitignore` covers them.
