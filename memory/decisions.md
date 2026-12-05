# Decisions

## Problem A

- Python 3 standard library only, so `run.sh` needs no install on a clean machine. Verified on Python 3.8.
- Logistic regression in plain Python over 27 pair features; threshold tuned on out of fold scores.
- Typo and spacing repair uses word counts from the two files being matched (ratio 20), not a fixed word list, so it adapts to unseen files.
- Blocking cap 30 rows per key; no recall lost on the sample.
- No one to one constraint: the key shows one A row can match several B rows.
- A margin rule (keep only pairs near each A row's best score) was tried and removed; cross validation switched it off in 4 of 5 folds.
- Renamed companies with no shared evidence (about 2.7% of true pairs) are not guessed.
- Claim set below the measurement because features were chosen after reading errors on the same sample.
- Time guard at 80 s writes partial output; change with `RECONCILE_BUDGET_S`.

## Problem B

- Only depositary records, treaty texts and the organisation's own pages count as sources.
- c-09 judged as written (Article 126 names no date): contradicted at 0.68.
- c-07: the "100th" in the ICAN release counts parties plus signatories; the depositary shows Tonga as the 75th party.
- Unverifiable used only for claims resting on private or confidential material.
