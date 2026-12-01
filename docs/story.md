# The story so far

This file tells the project in order, dead ends included. For numbers, sources and scripts, see [findings.md](findings.md).

A note on who did what. I chose the questions, pushed on the ideas and decided what counted as evidence. Claude, an AI coding assistant made by Anthropic, wrote the code, ran the experiments and drafted these texts at my direction. Two local language models (Qwen) appear as test subjects in chapter 6. When this story says "I", it means me running the project with those tools.

## 1. Two leftovers

The Zodiac sent four ciphers between 1969 and 1970. Amateurs cracked the 408-symbol one within a week. A team of three cracked the 340-symbol one in December 2020, after 51 years. Two remain: a 13-symbol line from April 1970 that the Zodiac introduced with "My name is", and a 32-symbol line from June 1970 that came with a road map and the promise that "the Map coupled with this code will tell you where the bomb is set."

```
Z13  AENz0K0M0[NAM
Z32  C9J|#Ok[AMf8?ORTGX6FDVj%HCELzPW9
```

People have proposed hundreds of solutions to both. I set out to learn what the ciphers can and cannot tell anyone, and to test every idea against a chance model before believing it.

## 2. Test the tools first

Before touching Z32, I had a homophonic solver written in Rust and raced it against AZdecrypt on synthetic ciphers. The two performed alike. At 32 symbols both recovered 5 to 14 percent of letters, and neither solved a single synthetic 32-symbol cipher. Both needed about 175 to 225 symbols before they solved most cases.

More search time made things worse in a specific way. On 32-symbol ciphers, longer runs found wrong English that scored higher than the true text, in 10 runs out of 10. A count of those impostors followed: for Z32, about 10^26 keys produce text that scores as English as the true answer would. A homophonic key for Z32 carries about 136 bits, and 32 symbols of English cannot pin that down. The unicity distance comes out near 43 symbols. Z32 has 32.

A better search cannot fix Z32. It needs about 86 more bits of information from outside the 32 symbols.

## 3. The strange little Z13

Z13 uses 8 distinct symbols in 13 positions. Sliding a 13-symbol window across the solved Z408 and Z340 never produced a window with so few distinct symbols. Others noticed this first (a 2021 forum thread on zodiackillerciphers.com and the winchxyz/zodiac-z13-z32 repository), and my count agrees with theirs.

The obvious readings came back empty:

- None of 63,898 English 13-letter windows from a book corpus fits Z13's repeat pattern.
- About 1 in 11 million first-plus-last name combinations for American men born 1920 to 1950 fits it.
- Slang phrases, suspects named in the press, and phrases built from the Zodiac's own vocabulary scored at chance.

The key-size model gives a clearer answer. If the Zodiac cycled homophones the way he did in Z408, Z13 most likely used a small key (90 percent interval 26 to 35 symbols, Bayes factor about 180 against a Zodiac-size key). If he picked homophones without cycling, the factor drops to 1.8. The data cannot tell those two cases apart.

## 4. The finding I had to take back

Z13 and Z32 share symbols and a few neighbouring pairs. My first statistic gave a Bayes factor of 38 to 40 for "same key," and it looked like a result.

I had picked that statistic after looking at the ciphers, so I had the test rebuilt: a Rust simulator generated cipher pairs, and a PyTorch classifier learned to tell same-key pairs from different-key pairs. On real Z408 and Z340 pairs the classifier reached an AUC of 0.8, so it works. On Z13 and Z32 it returned a Bayes factor near 1 with large keys and about 0.05 if Z13 used a small key. I now treat the kinship claim as unsupported. If you test an idea here, choose the statistic before you look at the ciphers.

## 5. Radians and inches

A month after the map, the Zodiac added: "The Mt. Diablo Code concerns Radians & # inches along the radians." Many solvers read Z32 as a direction and a distance from Mount Diablo.

The grammar I had built holds 943,093 distinct 32-letter sentences covering 3,333 direction and distance pairs. 371 of them fit Z32's three repeated symbols. Random patterns of the same shape fit a median of 174 sentences, so Z32's repeats do not favour radian phrases (p = 0.14). Phrases pointing at the Zodiac's crime scenes fit no more often than rotated decoys (p = 0.57).

Next came the Zodiac's own enciphering habits. In Z408 he cycled through a letter's homophones in order 65 percent of the time; in Z340, read in the order he wrote it, 36 percent. He almost never wrote the same symbol twice in a row for a letter that had alternatives. A joint model built on those habits passed validation on held-out windows of the real ciphers: on Z408 it ranked the true plaintext in the top 10 percent of candidates 74 percent of the time and gained 2.6 bits. On Z340 it gained nothing. On Z32 it gained about 1 bit, and its favourite answers depended on the phrase prior: swap the prior and the top 20 meanings share at most 2 entries.

## 6. Language models can read but not write

Could a language model close the gap? Qwen 2.5 (1.5B) picked the true sentence out of a solver's candidate list in most trials where the truth was on the list. The solver almost never put it there. Under hard constraints that enforce Z32's repeats, Qwen generated 4,800 phrases, and 3 of them contained a legible direction and distance. A larger local model, qwen3.5:9b, wrote 347 phrase templates that expanded to 8,141 sentences of 32 letters. None fit Z32.

## 7. The map, with a ruler

No one I could find had measured the drawing itself, so I did, with the criteria written down first. The crosshair sits on the summit of Mount Diablo, within 0.06 miles. Its vertical arm leans 2.6 degrees from the paper's vertical and its horizontal arm sits level, so the Zodiac did not rotate it to magnetic north. "0 is to be set to Mag. N." reads as an instruction to you, the reader. The circle's radius is about 0.3 inches. None of the pre-registered clues appeared.

While calibrating the scan, I found something else. The map prints "Scale: one inch equals approx 6.4 miles," and every radians solution I found uses that figure. Calibrating the scan against eight landmarks showed the map content drawn about 10 percent smaller than the scale bar says. A photograph of a full copy of the same map next to a ruler confirmed it: the scale bar measures 1.23 inches for 8 miles (the text promises 1.25), and the inset is 6.74 inches wide, which fits a true scale of about 7.0 to 7.2 miles per inch.

That matters to anyone who measures inches on this map. The popular reading "four radians and five inches" lands in San Francisco at 6.4 miles per inch. At the measured scale it leaves the city: it falls in the ocean off Daly City, or in the hills above Pacifica if you treat the top of the paper as north. The cipher model never supported that reading anyway (Bayes factor 0.35).

## 8. Where it stands

Stacking everything measured on Z32: the paper's edges remove about 1.9 bits of candidate meanings, land versus sea removes 0.2, and the cipher adds 0.9. That makes about 3 bits. Under the map hypothesis a unique answer needs 7 to 9 bits, so 4 to 6 are still missing. Without the map hypothesis the gap is about 86 bits.

The two short ciphers still hold. What this project adds is a measured map of the problem: how much information is missing, which tools help, and which popular claims fail a chance test. Real progress needs an outside clue that someone states before looking at the candidates, such as a place, a document or a second message. If you have one, open an issue with the "New test" template and run it through the same machinery.
