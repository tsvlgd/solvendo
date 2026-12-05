# Setup

Nothing to install. The program needs only `python3`, version 3.8 or newer, which ships with every current Linux distribution. It uses the Python standard library only and never touches the network.

## Run

```sh
./run.sh register_a.csv register_b.csv matches.csv
```

If `run.sh` lost its executable bit in transit: `chmod +x run.sh`, or run `sh run.sh ...`.

## If python3 is missing

On Debian or Ubuntu: `sudo apt-get install -y python3`. On Fedora or RHEL: `sudo dnf install -y python3`. No pip packages are needed.

## What was verified

| Check | Result |
| --- | --- |
| Python 3.12, one core (`taskset -c 0`) | 32 to 35 s, peak memory 550 MB |
| `python:3.8-slim` container, `--network none --cpus 1 --memory 2g`, code mounted read only | 44 s, output identical to the local run, tests pass |
| `check_format.py matches.csv` | passes |

The limit is 90 seconds. As a safety net for a much slower machine, the program stops matching at 80 seconds and writes the pairs found so far (it prints a warning if that happens). Change with `RECONCILE_BUDGET_S=<seconds>`.

## Tests

```sh
python3 -I -m unittest discover -s tests -v
```

## Retrain (not needed to run)

`src/model.json` holds the trained weights. To rebuild it and print the cross validated score:

```sh
python3 -I src/train.py data/register_a.csv data/register_b.csv data/sample_key.csv
```
