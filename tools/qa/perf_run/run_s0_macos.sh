#!/usr/bin/env bash
# One command for the owner on macOS. Opens a window and runs the S-0 spike
# for the proposed heat-soak (15 minutes unless config/perf/budgets.json says
# otherwise). Writes JSON. Does not change S-0 criterion status by itself.
#
#   tools/qa/perf_run/run_s0_macos.sh
#   tools/qa/perf_run/run_s0_macos.sh --dry-run
#   tools/qa/perf_run/run_s0_macos.sh /path/to/out.json
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT"

DRY_RUN=0
OUT="$ROOT/tests/spikes/s0/build/s0-perf.json"
if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN=1
  shift
fi
if [[ $# -ge 1 ]]; then
  OUT="$1"
fi

GODOT_BIN="${GODOT:-}"
if [[ -z "$GODOT_BIN" ]]; then
  candidates=(
    "/Applications/Godot.app/Contents/MacOS/Godot"
    "$HOME/Applications/Godot.app/Contents/MacOS/Godot"
    "/Applications/Godot_4.app/Contents/MacOS/Godot"
  )
  if command -v godot >/dev/null 2>&1; then
    candidates+=("$(command -v godot)")
  fi
  for candidate in "${candidates[@]}"; do
    if [[ -n "$candidate" && -x "$candidate" ]]; then
      GODOT_BIN="$candidate"
      break
    fi
  done
fi

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "dry-run: Godot will not be launched and no JSON will be written."
  echo "dry-run: repo=$ROOT"
  echo "dry-run: json_path=$OUT"
  if [[ -n "$GODOT_BIN" && -x "$GODOT_BIN" ]]; then
    echo "dry-run: godot=$GODOT_BIN"
  else
    echo "dry-run: godot=not found (set GODOT to the 4.7.2 editor binary on the Mac)"
  fi
  echo "dry-run: command=python3 $ROOT/tools/qa/perf_run/perf_run.py --spike --godot <godot> --out $OUT"
  exit 0
fi

if [[ -z "$GODOT_BIN" || ! -x "$GODOT_BIN" ]]; then
  echo "Godot 4.7.x was not found. Set GODOT to the editor binary. No JSON written." >&2
  exit 1
fi

mkdir -p "$(dirname "$OUT")"
echo "Running the S-0 spike windowed for the configured heat-soak. This is the owner's measurement. CI cannot replace it."
exec python3 "$ROOT/tools/qa/perf_run/perf_run.py" --spike --godot "$GODOT_BIN" --out "$OUT"
