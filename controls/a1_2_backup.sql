-- control_id: A1.2-BACKUP
-- tsc_id: A1.2
-- title: Backup and recovery infrastructure is maintained
-- rule: Every system that requires backups has a successful backup within the last 36 hours.
-- exception: One row per backup-required system with no successful backup, or whose newest successful backup is older than 36 hours.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT s.system AS resource_id,
       CASE WHEN b.last_ok IS NULL THEN 'no successful backup on record'
            ELSE 'newest successful backup older than 36 hours' END AS reason
FROM systems s
LEFT JOIN (SELECT system, MAX(taken_at) AS last_ok
           FROM backups WHERE status = 'success' GROUP BY system) b ON b.system = s.system
WHERE s.backup_required = 1
  AND (b.last_ok IS NULL
       OR strftime('%s', (SELECT value FROM meta WHERE key = 'as_of')) - strftime('%s', b.last_ok) > 36 * 3600);
