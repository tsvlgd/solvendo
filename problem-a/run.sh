#!/bin/sh
# Usage: ./run.sh register_a.csv register_b.csv matches.csv
# Needs only python3 (3.8 or newer). No packages, no network.
set -eu
if [ "$#" -ne 3 ]; then
  echo "usage: $0 register_a.csv register_b.csv matches.csv" >&2
  exit 2
fi
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 -I "$HERE/src/match.py" "$1" "$2" "$3"
