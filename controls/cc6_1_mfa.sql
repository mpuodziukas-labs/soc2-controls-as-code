-- control_id: CC6.1-MFA
-- tsc_id: CC6.1
-- title: Logical access is protected by strong authentication
-- rule: Every active user has multi-factor authentication enrolled and enabled.
-- exception: One row per active user with no enabled multi-factor record.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT u.user_id AS resource_id,
       CASE WHEN m.user_id IS NULL THEN 'no multi-factor record'
            ELSE 'multi-factor authentication not enabled' END AS reason
FROM users u
LEFT JOIN mfa_status m ON m.user_id = u.user_id
WHERE u.status = 'active'
  AND COALESCE(m.enabled, 0) = 0;
