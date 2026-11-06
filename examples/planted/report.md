# SOC 2 controls as code: assessment report

Dataset: planted (SYNTHETIC evidence)  
As of: 2026-06-30 12:00:00 UTC  
Result: 0 of 13 controls pass; 39 exceptions in total.

> Synthetic evidence. A mapping to SOC 2 criteria, not a SOC 2 report or attestation.

| Control | TSC | Status | Exceptions | Rule |
|---|---|---|---|---|
| CC1.4-TRAINING | CC1.4 | FAIL | 3 | Every active user completed security awareness training within the last 12 months; a new hire has 30 days from hire date. |
| CC6.1-MFA | CC6.1 | FAIL | 3 | Every active user has multi-factor authentication enrolled and enabled. |
| CC6.2-PROVISION | CC6.2 | FAIL | 5 | Every access grant links to an approved request for the same user, approved by someone other than the grantee, before the grant was made. |
| CC6.3-REVIEW | CC6.3 | FAIL | 2 | Every system that has active grants has a completed access review within the last 100 days. |
| CC6.3-REMOVAL | CC6.3 | FAIL | 3 | Every grant held by a terminated user is revoked within 24 hours of the termination time. |
| CC6.6-PERIMETER | CC6.6 | FAIL | 2 | Every high or critical perimeter alert is resolved within 7 days of being raised. |
| CC7.2-TRIAGE | CC7.2 | FAIL | 4 | Every alert is triaged within its severity SLA: critical 1 hour, high 4 hours, medium 24 hours, low 72 hours. |
| CC7.3-DECLARE | CC7.3 | FAIL | 2 | Every alert that triage dispositioned as an incident has an incident record. |
| CC7.4-POSTMORTEM | CC7.4 | FAIL | 3 | Every resolved incident has a postmortem recorded within 14 days of resolution. |
| CC8.1-CHANGE | CC8.1 | FAIL | 5 | Every production deploy links to a change with passing tests and an approval made before the deploy by someone other than the author. |
| CC9.2-VENDOR | CC9.2 | FAIL | 3 | Every vendor has a risk review within the last 12 months. |
| A1.2-BACKUP | A1.2 | FAIL | 2 | Every system that requires backups has a successful backup within the last 36 hours. |
| A1.3-RESTORE | A1.3 | FAIL | 2 | Every system that requires backups has a passing restore test within the last 90 days. |

## Exceptions

### CC1.4-TRAINING (CC1.4)

| resource_id | reason |
|---|---|
| u010 | no training record after the 30 day new-hire window |
| u011 | training older than 12 months |
| u012 | training older than 12 months |

### CC6.1-MFA (CC6.1)

| resource_id | reason |
|---|---|
| u003 | multi-factor authentication not enabled |
| u004 | multi-factor authentication not enabled |
| u005 | no multi-factor record |

### CC6.2-PROVISION (CC6.2)

| resource_id | reason |
|---|---|
| g0059 | grant has no request |
| g0060 | request not approved |
| g0061 | request approved by the grantee |
| g0062 | granted before approval |
| g0063 | request belongs to another user |

### CC6.3-REVIEW (CC6.3)

| resource_id | reason |
|---|---|
| github | latest access review older than 100 days |
| slack | no access review on record |

### CC6.3-REMOVAL (CC6.3)

| resource_id | reason |
|---|---|
| g0064 | access still active after termination |
| g0065 | revoked more than 24 hours after termination |
| g0066 | revoked more than 24 hours after termination |

### CC6.6-PERIMETER (CC6.6)

| resource_id | reason |
|---|---|
| al0063 | perimeter alert resolved after 7 days |
| al0064 | perimeter alert unresolved after 7 days |

### CC7.2-TRIAGE (CC7.2)

| resource_id | reason |
|---|---|
| al0065 | triaged after SLA |
| al0066 | untriaged and SLA elapsed |
| al0067 | triaged after SLA |
| al0068 | triaged after SLA |

### CC7.3-DECLARE (CC7.3)

| resource_id | reason |
|---|---|
| al0069 | alert dispositioned as incident has no incident record |
| al0070 | alert dispositioned as incident has no incident record |

### CC7.4-POSTMORTEM (CC7.4)

| resource_id | reason |
|---|---|
| inc011 | no postmortem 14 days after resolution |
| inc012 | postmortem recorded after 14 days |
| inc013 | no postmortem 14 days after resolution |

### CC8.1-CHANGE (CC8.1)

| resource_id | reason |
|---|---|
| d0051 | deploy has no linked change |
| d0052 | change not approved |
| d0053 | approver is the author |
| d0054 | tests did not pass |
| d0055 | deployed before approval |

### CC9.2-VENDOR (CC9.2)

| resource_id | reason |
|---|---|
| v009 | vendor never reviewed |
| v010 | last review older than 12 months |
| v011 | last review older than 12 months |

### A1.2-BACKUP (A1.2)

| resource_id | reason |
|---|---|
| aws | no successful backup on record |
| github | newest successful backup older than 36 hours |

### A1.3-RESTORE (A1.3)

| resource_id | reason |
|---|---|
| aws | no passing restore test on record |
| postgres | newest passing restore test older than 90 days |
