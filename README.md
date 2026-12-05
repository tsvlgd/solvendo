# Solvendo

Two problems: a record reconciler and a claim verifier. The brief is in `problem-statement.pdf`.

| Folder | Contents | Start here |
| --- | --- | --- |
| `problem-a/` | The Reconciler: match company rows across two registers | `problem-a/README.md` |
| `problem-b/` | The Verifier: verdicts and confidence for thirty claims | `problem-b/README.md` |
| `memory/` | Project state for agent sessions | |

## Checklist from the brief

| Item | Where | State |
| --- | --- | --- |
| Problem A answer | `problem-a/matches.csv` | 31,575 pairs, format checker passes |
| Problem A entry point | `problem-a/run.sh` | about 33 s on one core, no network, Python 3.8+ standard library |
| Problem A install steps | `problem-a/SETUP.md` | nothing to install |
| Problem A expected score | `problem-a/claims.json` | F1 0.968 claimed; 0.972 measured by cross validation |
| Problem B answers | `problem-b/answers.json` | 30 answers, format checker passes |
| Problem B expected score | `problem-b/claims_check.json` | 27 correct, Brier 0.17, derived from stated confidences |

Source files were scanned before use; see `SECURITY_SCAN.md`. Checksums of the original inputs are in `SOURCE_CHECKSUMS.txt`.
