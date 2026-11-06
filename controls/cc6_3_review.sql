-- control_id: CC6.3-REVIEW
-- tsc_id: CC6.3
-- title: Access rights are reviewed against roles
-- rule: Every system that has active grants has a completed access review within the last 100 days.
-- exception: One row per system with active grants and no review, or only a review older than 100 days.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT s.system AS resource_id,
       CASE WHEN a.last_review IS NULL THEN 'no access review on record'
            ELSE 'latest access review older than 100 days' END AS reason
FROM (SELECT DISTINCT system FROM roles WHERE revoked_at IS NULL) s
LEFT JOIN (SELECT system, MAX(completed_at) AS last_review
           FROM access_reviews GROUP BY system) a ON a.system = s.system
WHERE a.last_review IS NULL
   OR strftime('%s', (SELECT value FROM meta WHERE key = 'as_of')) - strftime('%s', a.last_review) > 100 * 86400;
