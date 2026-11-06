-- control_id: A1.3-RESTORE
-- tsc_id: A1.3
-- title: Recovery plan procedures are tested
-- rule: Every system that requires backups has a passing restore test within the last 90 days.
-- exception: One row per backup-required system with no passing restore test, or whose newest passing test is older than 90 days.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT s.system AS resource_id,
       CASE WHEN t.last_pass IS NULL THEN 'no passing restore test on record'
            ELSE 'newest passing restore test older than 90 days' END AS reason
FROM systems s
LEFT JOIN (SELECT system, MAX(tested_at) AS last_pass
           FROM restore_tests WHERE result = 'pass' GROUP BY system) t ON t.system = s.system
WHERE s.backup_required = 1
  AND (t.last_pass IS NULL
       OR strftime('%s', (SELECT value FROM meta WHERE key = 'as_of')) - strftime('%s', t.last_pass) > 90 * 86400);
