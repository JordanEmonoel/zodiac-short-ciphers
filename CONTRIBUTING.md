# Contributing

Thanks for looking. This project tests ideas about two short ciphers, so a contribution is most useful when someone else can check it.

## Propose a new test

1. Open an issue with the **New test** template **before** you run anything. Write down the hypothesis, the statistic, the null model and the threshold. The issue's timestamp serves as your pre-registration.
2. Run it. Put code in `python/` or `rust/<crate>/`, inputs in `data/`, raw output in `results/`.
3. Add a line to `results/LOG.md`, whatever the outcome, and a row to `docs/findings.md`.
4. Open a pull request that links the issue.

If you change the plan after seeing results, say so in a "Deviations" section of the issue. Do not edit the original plan.

## Rules for evidence

- State the null model as a procedure someone can run (for example "the same places rotated around Mount Diablo in 1-degree steps").
- Count every variant you tried. Ten statistics tried and one reported is a different result from one statistic tried.
- Report negative results. They save the next person a week.
- Keep randomness seeded and print the seed.

## Code

- Paths stay relative. Scripts run from inside `data/`; nothing should mention a folder on your own machine.
- Rust crates stay dependency-free where you can manage it, and keep their `Cargo.lock`.
- Pin new Python packages in `requirements.txt`.
- Headers and output in English for new code. Translating old Portuguese headers is welcome.

## What not to submit

- Copyrighted images, scans or books. Link to them in `data/external/README.md`.
- Lists or examples that tie private people, or named suspects, to the case. Report aggregate rates instead.
- Credentials, personal paths, or your email in code or data.

## Before your first push

Set your commit email to your GitHub noreply address and scan the tree:

```sh
git config user.email "ID+USERNAME@users.noreply.github.com"
git grep -nI -e "C:\\Users" -e "/home/" -e "/Users/" -e "@gmail" -e "AppData"
```

By contributing you agree that your code goes out under MIT, your text under CC BY 4.0, and your project data under CC0.
