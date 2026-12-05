# Problem A: The Reconciler

Finds rows in two company registers that are the same company.

```sh
./run.sh register_a.csv register_b.csv matches.csv
```

Python 3 standard library only, about 33 seconds on one core, no network. See `SETUP.md`.

## Result

| Measure (5 fold cross validation on the sample key) | Value |
| --- | --- |
| Precision | 0.986 |
| Recall | 0.958 |
| F1 | 0.972 (95% interval 0.966 to 0.977) |
| Claimed in `claims.json` | F1 0.968 (a judgement: the measured figure with a small cut, see below) |

## How it works

```
read both files
   -> learn word counts from both files (Vocab)
   -> repair names: broken spacing, typos, abbreviations, legal forms
   -> blocking: propose candidate pairs that share a key
   -> gate: drop pairs that cannot reach the threshold
   -> features + logistic regression score
   -> keep pairs above the threshold -> matches.csv
```

1. Normalise (`src/reconcile/normalize.py`). Lowercase, drop dots so `L.L.C.` equals `LLC`, map abbreviations (`Intl`, `Bros`, `Pvt`, `O/S`), separate legal form tokens from the core name. Dates are parsed in every format seen; slash dates keep both day first and month first readings because both files mix them. Cities reduce to three letters because both files sometimes write `SIN` for Singapore. Accents are folded, so `Müller` equals `Muller`.
2. Repair from the data (`Vocab`). Word counts over both files tell typos from real words: a typo sits one edit from a word at least 20 times more frequent, while two real brands one letter apart (`Hiraara`, `Niraara`) have similar counts and stay distinct. The same counts fix moved or missing spaces (`PowerL TDA`, `FinancePte`). No word list is hard coded, so this adapts to unseen files.
3. Blocking (`blocking.py`). Comparing all pairs would be 2.5 billion comparisons. Each row emits keys: pairs of name tokens where one may carry a typo, the joined name, registry reference digits, address, full date, and first word plus city for truncated names. Rows sharing a key become candidates; keys shared by more than 30 rows are ignored. About 0.86 million candidates, containing 96.6% of the true pairs in the sample key.
4. Score (`features.py`, `model.py`). 27 features: name agreement, agreement or conflict on country, city, date, address and reference, how common the name is, truncation, and "names differ but documents agree" for renamed companies. A logistic regression written in plain Python gives the score.
5. Speed. A cheap upper bound on the score drops about 86% of candidates before the costly name comparison. It is exact: output on the full provided files is identical with and without it, and a test checks on a small fixture that the bound is never below the full score.

## What the sample key can and cannot tell

- It lists every true match for 2,500 A rows, including "no match" (920 rows) and several matches (66 rows, because B holds duplicates). So the output must allow one A row to pair with several B rows and must not force every row to match.
- Precision can only be checked on predicted pairs whose A row is in the sample. Counting all 31,575 predicted pairs against a key of 1,649 would look like 5% precision, which would be wrong.
- I tuned and measured on different rows (cross validation). The five folds score from 0.967 to 0.981, a reminder that 500 rows is a noisy ruler; the pooled figure over all 2,500 is the one to quote.
- Cross validation cannot remove one bias: I chose the abbreviation list, the block size and several features after reading errors on these same 2,500 rows. The shipped model is also refit on all rows, so it is not exactly the model each fold measured. That is why the claim sits below the measurement.
- It cannot tell me how the hidden files differ.

## Known limits

- 3.4% of true pairs in the sample are never proposed. Most (2.7%) are renamed companies sharing no name token and no reference, address or full date; the rest share only one common word or have a blank name on one side. Guessing them would cost more precision than it gains recall.
- Rows with a blank name (about 0.6% of rows) can only be matched on address, date and reference. Of the 4 such predicted pairs inside the sample, 2 are correct, so this small group is much less reliable than the rest.
- Identical names in the same country are sometimes different companies. With no other field filled in, the program cannot tell and accepts the match.
- The abbreviation map is a fixed list of common business short forms. A new short form in unseen data is only caught if it is one edit from a frequent word.

## Files

| Path | Purpose |
| --- | --- |
| `run.sh` | entry point |
| `src/match.py` | command line program |
| `src/reconcile/` | normalise, block, features, model |
| `src/model.json` | trained weights and threshold |
| `src/train.py`, `src/evaluate.py` | training and cross validation |
| `tests/` | unit and end to end tests (11) |
| `matches.csv` | answer for the provided files |
| `claims.json` | expected score and how it was measured |
