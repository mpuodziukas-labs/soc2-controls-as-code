# SOC 2 controls as code

[![CI](https://github.com/mpuodziukas-labs/soc2-controls-as-code/actions/workflows/ci.yml/badge.svg)](https://github.com/mpuodziukas-labs/soc2-controls-as-code/actions/workflows/ci.yml)

<!-- if-then:begin sha=9cdf27bd -->
Fails when any control query's exception count differs from the planted count.

| if | then | expect |
|---|---|---|
| you want to see clean evidence at zero exceptions with the planted counts matching; no exit 1 demo exists, so this is verify with exit 0 | run `bash scripts/verify.sh` | exit 0, last lines below |

```text
verify: GREEN clean 0 exceptions on 13/13 controls; planted counts match on 13/13
```

| caught | limit |
|---|---|
| verify GREEN; clean 0 exceptions on 13/13 controls; planted counts match on 13/13 | Evidence is synthetic and the output is a mapping, not an audit opinion; thresholds are illustrative. |

Exit 0 means these checks passed on this repo's own cases. It does not grade any other result.
<!-- if-then:end -->

Each SOC 2 control here is one SQL query over an evidence store. The query returns the exceptions: one row per failing resource. Zero rows means the control is satisfied. A Bash script builds the evidence, runs every query and checks the result. A Python runner writes a pass/fail report and an OSCAL assessment-results JSON document.

All evidence is synthetic. A seeded generator produces a clean dataset and a copy of it with a fixed set of planted exceptions.

The requirements are in `SPEC.md`; `python3 tools/spec_trace.py --table` prints the test that covers each one.

## Honesty Statement

All evidence is synthetic, produced by a seeded generator. The results show that each control query passes on the clean data and fails on the planted exceptions with the expected counts. The mutation check catches each control query. They do not show that any real organization meets a SOC 2 criterion, and nothing here is an attestation. See Limitations.

## Quickstart

```sh
make test
```

## What it shows

- Every control passes on clean data (0 exceptions on 13 of 13 controls).
- Every control fails on planted data, with exactly the expected number of exceptions (39 planted exceptions in total).
- Each control turns red when its query is replaced by one that always returns zero rows. The mutation check does this per control and confirms verification fails for that control: `controls killed 13/13`.
- The OSCAL document has the fields it claims, checked by a shape test. It carries the exception count and the SHA-256 of the exact query that produced each finding.

## Running the controls

Needs Python 3.9 or newer (standard library only), Bash, and `pytest` for the tests. `shellcheck` is optional. Timed once on one laptop, `verify.sh` took 0.2 s and `verify.sh --selftest` 1.0 s, so the commands below fit well inside 60 seconds.

```
python3 gen_evidence.py --seed 7 --out build
python3 run_controls.py --db build/planted.db --out-dir build/planted
bash scripts/verify.sh
bash scripts/verify.sh --selftest
python3 -m pytest
```

The first two commands write `build/planted/report.md` and `build/planted/assessment-results.json`. Checked-in copies for both datasets are in `examples/`. `python3 scripts/run_all.py all` runs the same steps CI runs.

`verify.sh` exits 0 when everything matches and 1 otherwise, printing a line such as `FAIL planted CC6.1-MFA: expected 3 got 2` for each failing control.

## Controls

Mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation.

| Control | TSC id | Rule (query returns violations) | Planted |
|---|---|---|---|
| CC1.4-TRAINING | CC1.4 | Every active user completed security awareness training in the last 12 months; new hires get 30 days. | 3 |
| CC6.1-MFA | CC6.1 | Every active user has multi-factor authentication enabled. | 3 |
| CC6.2-PROVISION | CC6.2 | Every grant links to an approved request for the same user, approved by someone else, before the grant. | 5 |
| CC6.3-REVIEW | CC6.3 | Every system with active grants has an access review in the last 100 days. | 2 |
| CC6.3-REMOVAL | CC6.3 | Every grant of a terminated user is revoked within 24 hours of termination. | 3 |
| CC6.6-PERIMETER | CC6.6 | High and critical perimeter alerts are resolved within 7 days. | 2 |
| CC7.2-TRIAGE | CC7.2 | Every alert is triaged within its SLA: critical 1 h, high 4 h, medium 24 h, low 72 h. | 4 |
| CC7.3-DECLARE | CC7.3 | Every alert dispositioned as an incident has an incident record. | 2 |
| CC7.4-POSTMORTEM | CC7.4 | Every resolved incident has a postmortem within 14 days of resolution. | 3 |
| CC8.1-CHANGE | CC8.1 | Every production deploy links to a change with passing tests and an approval, made before the deploy, by someone other than the author. | 5 |
| CC9.2-VENDOR | CC9.2 | Every vendor was reviewed in the last 12 months. | 3 |
| A1.2-BACKUP | A1.2 | Every backup-required system has a successful backup in the last 36 hours. | 2 |
| A1.3-RESTORE | A1.3 | Every backup-required system has a passing restore test in the last 90 days. | 2 |

Each file in `controls/` starts with a header giving the control id, TSC id, a paraphrased title, the rule and the mapping note. `controls.tsv` lists `control_id`, `tsc_id`, `sql_file`, `expected_clean` (always 0) and `expected_planted`.

Where the mapping is a judgment call: restore testing is placed under A1.3 (recovery plan testing) and backup freshness under A1.2. Training is placed under CC1.4 (commitment to competence). Access review is placed under CC6.3 (role-based access and its review).

## Proof of detection

Planted data is the clean data plus a fixed set of exceptions added by `plant()` in `gen_evidence.py`. Examples are a deploy with no change record and a grant approved by its own grantee. Others are a perimeter alert open for 12 days and a restore test older than 90 days. The counts per control do not depend on the seed, and a test checks that with a second seed.

The clean data also holds boundary cases that must stay compliant. Examples are a revocation at exactly 24 hours, a triage at exactly the SLA, and a postmortem at exactly 14 days. They show the comparisons are strict where the rule says "within".

The mutation check (`bash scripts/verify.sh --selftest`) copies the controls to a temporary directory. One control at a time, it wraps the query so it returns no rows (equivalent to adding `AND 1=0`). It requires the mutant to run without error, requires verification to fail for that control, and requires no other control to be disturbed. A mutant that fails to run is not counted as killed. The result is printed as `controls killed 13/13`.

## Files

- `schema.sql`: the evidence tables.
- `gen_evidence.py`: seeded generator for the clean and planted databases.
- `controls/*.sql`, `controls.tsv`: the controls and their expected counts.
- `run_controls.py`: runs the controls, writes `report.md`, `assessment-results.json` and `counts.tsv`.
- `scripts/verify.sh`: build, run and assert, plus `--selftest`.
- `tests/`: tests for detection, clean data, OSCAL shape, headers and repository hygiene.

## Assessment-results document

`assessment-results.json` follows the OSCAL assessment-results layout for the fields used here: metadata, `import-ap`, one result with `reviewed-controls`, one observation and one finding per control. A finding's `target.status.state` is `satisfied` or `not-satisfied`. Properties carry the control id, TSC id, exception count and the SHA-256 of the query file. UUIDs are derived from the dataset and query hash, and timestamps come from the dataset's as-of date, so output is reproducible. The shape test checks the subset this project emits; it is not the full NIST schema.

## Limits

All evidence is synthetic, produced by a seeded generator. The results show that each control query passes on the clean data and fails on the planted exceptions with the expected counts. The mutation check catches each control query. They do not show that any real organization meets a SOC 2 criterion, and nothing here is an attestation.

In short: synthetic evidence; a mapping to SOC 2 criteria, not a SOC 2 report or attestation. Passing these queries says nothing about a real organization. A real audit needs real evidence, a defined scope, and an independent auditor. The rules and thresholds (24 hours, 90 days and so on) are illustrative choices, not requirements taken from the criteria.

## Inspired by

strongdm/comply and getprobo/probo (SOC 2 programs), turbot/steampipe (controls as SQL), prowler-cloud/prowler (a finding per resource), IBM/compliance-trestle and usnistgov/OSCAL (assessment-results). No code was copied from them; the design here is independent.

## License

MIT. See `LICENSE`.
