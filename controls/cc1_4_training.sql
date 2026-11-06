-- control_id: CC1.4-TRAINING
-- tsc_id: CC1.4
-- title: Staff are trained and kept competent in security duties
-- rule: Every active user completed security awareness training within the last 12 months; a new hire has 30 days from hire date.
-- exception: One row per active user whose training is missing or older than 12 months.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT u.user_id AS resource_id,
       CASE WHEN u.training_completed_at IS NULL THEN 'no training record after the 30 day new-hire window'
            ELSE 'training older than 12 months' END AS reason
FROM users u
WHERE u.status = 'active'
  AND CASE WHEN u.training_completed_at IS NULL
           THEN strftime('%s', (SELECT value FROM meta WHERE key = 'as_of')) - strftime('%s', u.hired_at) > 30 * 86400
           ELSE strftime('%s', (SELECT value FROM meta WHERE key = 'as_of')) - strftime('%s', u.training_completed_at) > 365 * 86400
      END;
