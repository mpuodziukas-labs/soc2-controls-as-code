#!/usr/bin/env bash
# Build the synthetic evidence, run every control, and assert the expected counts.
#   verify.sh             clean data must give 0 exceptions on every control, planted
#                         data must give exactly the expected count per control
#   verify.sh --selftest  mutation proof: weaken each control in turn so it always
#                         returns 0 rows and require verification to go RED for it
# Exit 0 on success, 1 on any failure; failing controls are named on stdout.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SEED=7
TSV="$ROOT/controls.tsv"
MODE="${1:-verify}"

case "$MODE" in
  verify | --selftest) ;;
  *) echo "usage: verify.sh [--selftest]" >&2; exit 2 ;;
esac

TMP=$(mktemp -d "${TMPDIR:-/tmp}/soc2.XXXXXX")
trap 'rm -rf "${TMP:?}" || true' EXIT

build_dbs() {
  python3 -P "$ROOT/gen_evidence.py" --seed "$SEED" --out "$TMP/db" >/dev/null
}

# run_set DB TSV OUTDIR
run_set() {
  python3 -P "$ROOT/run_controls.py" --db "$1" --tsv "$2" --out-dir "$3" >/dev/null </dev/null
}

# assert_counts OUTDIR COLUMN LABEL
# COLUMN is the expected-count column in controls.tsv (4 clean, 5 planted).
# Prints one FAIL line per control whose count differs; returns 1 if any.
assert_counts() {
  awk -F'\t' -v col="$2" -v label="$3" '
    NR == FNR { if (FNR > 1) { want[$1] = $col; order[++n] = $1 } next }
    FNR > 1   { got[$1] = $2 }
    END {
      bad = 0
      for (i = 1; i <= n; i++) {
        id = order[i]
        g = (id in got) ? got[id] : "missing"
        if (g != want[id]) {
          printf "FAIL %s %s: expected %s got %s\n", label, id, want[id], g
          bad = 1
        }
      }
      if (n == 0) { print "FAIL " label ": no controls in controls.tsv"; bad = 1 }
      exit bad
    }' "$TSV" "$1/counts.tsv"
}

control_total() {
  awk 'END { print (NR > 1) ? NR - 1 : 0 }' "$TSV"
}

# mutate SRC DST: wrap the query so it can never return a row (the same effect
# as adding AND 1=0 to the final filter).
mutate() {
  {
    echo 'SELECT * FROM ('
    sed '$ s/;[[:space:]]*$//' "$1"
    echo ') WHERE 1 = 0;'
  } >"$2"
}

verify() {
  local rc=0 total
  total="$(control_total)"
  build_dbs
  if ! run_set "$TMP/db/clean.db" "$TSV" "$TMP/clean"; then
    echo "FAIL clean: runner error"
    rc=1
  elif ! assert_counts "$TMP/clean" 4 clean; then
    rc=1
  fi
  if ! run_set "$TMP/db/planted.db" "$TSV" "$TMP/planted"; then
    echo "FAIL planted: runner error"
    rc=1
  elif ! assert_counts "$TMP/planted" 5 planted; then
    rc=1
  fi
  if [ "$rc" -eq 0 ] && [ "$total" -gt 0 ]; then
    echo "verify: GREEN clean 0 exceptions on $total/$total controls; planted counts match on $total/$total"
    return 0
  fi
  echo "verify: RED"
  return 1
}

selftest() {
  local total killed=0 cid sqlf work fails
  total="$(control_total)"
  if [ "$total" -eq 0 ]; then
    echo "selftest: no controls found"
    return 1
  fi
  build_dbs
  run_set "$TMP/db/planted.db" "$TSV" "$TMP/base"
  if ! assert_counts "$TMP/base" 5 planted >/dev/null; then
    echo "selftest: baseline is RED, mutation proof would be meaningless"
    return 1
  fi
  while IFS=$'\t' read -r cid _ sqlf _ _; do
    work="$TMP/mut/$cid"
    mkdir -p "$work/controls"
    cp "$ROOT"/controls/*.sql "$work/controls/"
    cp "$TSV" "$work/controls.tsv"
    mutate "$ROOT/$sqlf" "$work/$sqlf"
    if cmp -s "$ROOT/$sqlf" "$work/$sqlf"; then
      echo "NOT KILLED $cid: mutation changed nothing"
      continue
    fi
    if ! run_set "$TMP/db/planted.db" "$work/controls.tsv" "$TMP/mutout/$cid"; then
      echo "NOT KILLED $cid: mutant failed to run (a syntax error is not a kill)"
      continue
    fi
    fails="$(assert_counts "$TMP/mutout/$cid" 5 planted || true)"
    case "$fails" in
      "FAIL planted $cid: "*)
        if [[ "$fails" == *$'\n'* ]]; then
          echo "NOT KILLED $cid: mutant disturbed other controls"
        else
          killed=$((killed + 1))
        fi
        ;;
      *) echo "NOT KILLED $cid: verification stayed GREEN" ;;
    esac
  done < <(tail -n +2 "$TSV")
  echo "controls killed $killed/$total"
  [ "$killed" -eq "$total" ]
}

if [ "$MODE" = "--selftest" ]; then
  selftest
else
  verify
fi
