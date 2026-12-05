# AGENTS.md

Two problems: a record reconciler (Problem A) and a claim verifier (Problem B). The brief is `problem-statement.pdf`.

- Problem A (`problem-a/`): Python 3 standard library only, so `run.sh` works on a clean Linux machine with no internet. Must finish in under 90 seconds on one core. Validate output with `python3 problem-a/check_format.py matches.csv`.
- Problem B (`problem-b/`): only primary official documents count as sources. Validate with `python3 problem-b/check_format.py answers.json claims.json`.
- Never hard code company names from the data. Never tune and measure on the same half of the sample key.
- Docs: no emojis, no hyphens in prose.
- Project memory lives in `memory/`; read `memory/INDEX.md` first.
