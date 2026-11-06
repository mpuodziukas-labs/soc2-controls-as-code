# SOC 2 controls as code: assessment report

Dataset: clean (SYNTHETIC evidence)  
As of: 2026-06-30 12:00:00 UTC  
Result: 13 of 13 controls pass; 0 exceptions in total.

> Synthetic evidence. A mapping to SOC 2 criteria, not a SOC 2 report or attestation.

| Control | TSC | Status | Exceptions | Rule |
|---|---|---|---|---|
| CC1.4-TRAINING | CC1.4 | PASS | 0 | Every active user completed security awareness training within the last 12 months; a new hire has 30 days from hire date. |
| CC6.1-MFA | CC6.1 | PASS | 0 | Every active user has multi-factor authentication enrolled and enabled. |
| CC6.2-PROVISION | CC6.2 | PASS | 0 | Every access grant links to an approved request for the same user, approved by someone other than the grantee, before the grant was made. |
| CC6.3-REVIEW | CC6.3 | PASS | 0 | Every system that has active grants has a completed access review within the last 100 days. |
| CC6.3-REMOVAL | CC6.3 | PASS | 0 | Every grant held by a terminated user is revoked within 24 hours of the termination time. |
| CC6.6-PERIMETER | CC6.6 | PASS | 0 | Every high or critical perimeter alert is resolved within 7 days of being raised. |
| CC7.2-TRIAGE | CC7.2 | PASS | 0 | Every alert is triaged within its severity SLA: critical 1 hour, high 4 hours, medium 24 hours, low 72 hours. |
| CC7.3-DECLARE | CC7.3 | PASS | 0 | Every alert that triage dispositioned as an incident has an incident record. |
| CC7.4-POSTMORTEM | CC7.4 | PASS | 0 | Every resolved incident has a postmortem recorded within 14 days of resolution. |
| CC8.1-CHANGE | CC8.1 | PASS | 0 | Every production deploy links to a change with passing tests and an approval made before the deploy by someone other than the author. |
| CC9.2-VENDOR | CC9.2 | PASS | 0 | Every vendor has a risk review within the last 12 months. |
| A1.2-BACKUP | A1.2 | PASS | 0 | Every system that requires backups has a successful backup within the last 36 hours. |
| A1.3-RESTORE | A1.3 | PASS | 0 | Every system that requires backups has a passing restore test within the last 90 days. |
