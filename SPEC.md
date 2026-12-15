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
