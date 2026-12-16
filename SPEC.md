# SPEC: soc2-controls-as-code

Shows that each of 13 control queries passes on clean synthetic evidence and fails with the expected count on planted exceptions.

| Claim | Check |
|---|---|
| Detection, clean-data, OSCAL shape and hygiene tests pass | `make test` |
| Each of 5 single-line source edits makes the tests fail | `make mutants` |
| The checked-in examples regenerate from seed 7 | `make regen` |
| Weakening any one control to return no rows turns verification red for it | `bash scripts/verify.sh --selftest` |
| Clean data gives 0 exceptions and planted data gives the expected counts | `bash scripts/verify.sh` |

Out of scope: real organizations, real evidence, any SOC 2 attestation.

Shows, with runnable checks, that each control here is one SQL query over an evidence store, that every query passes on clean synthetic data, fails on planted exceptions with an exact expected count, and can be shown to fail when weakened. For engineers who want to re-derive the result, not trust it.

This is a mapping to SOC 2 criteria, not a SOC 2 report or attestation. See `README.md` (Limits).

## Problem

Control evidence is often a screenshot or a spreadsheet row that nobody can re-run. A control written as a query returns its exceptions, so "satisfied" means zero rows and every failure names its resource. The risk is a query that can never fail, so this repository also checks that each control can go red.

## Non-goals

- No claim that any real organization meets a SOC 2 criterion, and no attestation.
- No real evidence: all data comes from a seeded generator and is synthetic.
- No full NIST OSCAL schema validation; the shape test covers the fields this project emits.
- The thresholds (24 hours, 90 days and so on) are illustrative choices, not taken from the criteria.

## Requirements

Each requirement has one ID and names the command whose output decides it. A test covers a requirement with the tag `covers: R<n>` in a comment. Commands run from the repository root with Python 3.9 or newer, Bash and `pytest`.

- **R1** The control list is well formed: `controls.tsv` has the fixed header, unique control ids, valid TSC ids, an existing SQL file per row with expected clean count 0 and expected planted count at least 1, and no SQL file is left out of the list. Each SQL file carries a header with control id, TSC id, title, rule, the mapping note and a synthetic evidence label, and holds exactly one statement ending in a semicolon. Oracle: `python3 -m pytest -k "test_tsv or test_no_orphan or test_header or test_sql_is"` prints `28 passed`.
- **R2** Every control returns zero exceptions on the clean dataset, including the boundary cases that must stay compliant. Oracle: `bash scripts/verify.sh` prints `verify: GREEN clean 0 exceptions on 13/13 controls; planted counts match on 13/13`.
- **R3** Every control returns exactly its expected number of exceptions on the planted dataset (39 in total), the counts do not depend on the seed, and every exception row names a unique resource and a reason. Oracle: `python3 -m pytest -k "test_planted_exceptions_detected or test_counts_independent or test_exception_rows"` prints `27 passed`.
- **R4** Every control can fail: weakening each query in turn so it returns no rows turns verification red for that control and no other, and a mutant that fails to run is not counted as killed. Oracle: `bash scripts/verify.sh --selftest` prints `controls killed 13/13`.
- **R5** Verification exits 1 and names the broken control when a query is wrong. Oracle: `python3 -m pytest -k test_verify_goes_red` prints `1 passed`.
- **R6** The generator is deterministic for a seed and different for another seed, planted data is the clean data plus exceptions, and every database is labelled synthetic with an as-of date. Oracle: `python3 gen_evidence.py --seed 7 --out "$TMPDIR/ev"` prints `wrote` lines ending `(SYNTHETIC, seed 7)`, and `python3 -m pytest -k "test_generator or test_planted_is or test_evidence_labelled"` prints `3 passed`.
- **R7** The runner fails closed: a control whose SQL does not run, and an empty control list, each exit nonzero rather than reporting a pass. Oracle: `python3 -m pytest -k test_runner_fails` prints `2 passed`.
- **R8** The report lists every control for both datasets, states the synthetic label and the not-an-attestation line, and counts passing controls. Oracle: `python3 run_controls.py --db "$TMPDIR/ev/clean.db" --out-dir "$TMPDIR/cl"` prints `13 of 13 controls pass (clean, SYNTHETIC)`, and the same with `planted.db` prints `0 of 13 controls pass (planted, SYNTHETIC)`.
- **R9** The OSCAL assessment-results document has the fields this project relies on (one observation and one finding per control, resolvable observation links, hashes, a state that agrees with the exception count), carries the SHA-256 of the exact query, is marked synthetic, and the shape check rejects broken documents. Oracle: `python3 -m pytest tests/test_oscal_shape.py` prints `6 passed`.
- **R10** The checked-in examples are the output of a fresh run: report and assessment-results for both datasets regenerate byte for byte. Oracle: `python3 -m pytest -k test_checked_in_examples` prints `1 passed`.
- **R11** Repository hygiene is enforced: no em dashes in any text file, the README has its required sections, its control table and counts match `controls.tsv`, it contains no local paths or tool names, and the license and CI file are present. Oracle: `python3 -m pytest tests/test_repo_hygiene.py` prints `6 passed`.
- **R12** `scripts/verify.sh` passes shellcheck. Oracle: `shellcheck scripts/verify.sh` exits 0 with no output.
- **R13** `scripts/verify.sh` rejects an unknown argument with exit 2 and a usage line on stderr. Oracle: `bash scripts/verify.sh --bogus` prints `usage: verify.sh [--selftest]` and exits 2.
- **R14** Every requirement in this file is covered by a tagged test, and the test command fails on an uncovered requirement. Oracle: `python3 tools/spec_trace.py SPEC.md tests` prints `spec-trace: GREEN requirements covered 14/14`.

## Failure modes (pre-mortem)

| command | cause | check |
|---|---|---|
| `bash scripts/verify.sh --selftest` | a control query can never return a row | the mutation check (R4) and the planted counts (R3) |
| `python3 -m pytest -k test_runner_fails` | a runner that matches no controls reports green | empty-list test (R7) |
| `python3 -m pytest tests/test_repo_hygiene.py` | a README number drifts from the data | table and count test (R11) |
| `python3 -m pytest -k test_checked_in_examples` | an example goes stale | byte comparison against a fresh run (R10) |
| `python3 -m pytest tests/test_spec_trace.py` | a requirement is added with no test | `tests/test_spec_trace.py` fails naming it (R14) |

## Traceability

`python3 tools/spec_trace.py --table` prints the requirement-to-test map. `python3 -m pytest` runs the trace check and fails on any uncovered requirement or unknown tag.

## Limits

- All evidence is synthetic, and the results say nothing about a real organization.
- `scripts/verify.sh` removes its temporary directory in an exit trap. Where a shell forbids deleting files, `verify.sh` prints its result line and then exits nonzero, and the two tests that run it as a subprocess (the ones covering R4 and R5) fail for that reason only. Run `python3 -m pytest` outside such a sandbox to confirm `91 passed`.
- The oracle for R5 is a test that edits a copy of the repository and expects the script to exit 1; it needs a writable temporary directory.
