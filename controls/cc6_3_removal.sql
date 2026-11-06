-- control_id: CC6.3-REMOVAL
-- tsc_id: CC6.3
-- title: Access is removed when it is no longer needed
-- rule: Every grant held by a terminated user is revoked within 24 hours of the termination time.
-- exception: One row per grant that is still active, or was revoked more than 24 hours after termination.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT r.grant_id AS resource_id,
       CASE WHEN r.revoked_at IS NULL THEN 'access still active after termination'
            ELSE 'revoked more than 24 hours after termination' END AS reason
FROM terminations t
JOIN roles r ON r.user_id = t.user_id
WHERE r.revoked_at IS NULL
   OR strftime('%s', r.revoked_at) - strftime('%s', t.terminated_at) > 24 * 3600;
