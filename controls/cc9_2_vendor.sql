-- control_id: CC9.2-VENDOR
-- tsc_id: CC9.2
-- title: Vendors and business partners are assessed and monitored
-- rule: Every vendor has a risk review within the last 12 months.
-- exception: One row per vendor never reviewed or last reviewed more than 12 months ago.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT v.vendor_id AS resource_id,
       CASE WHEN v.last_reviewed_at IS NULL THEN 'vendor never reviewed'
            ELSE 'last review older than 12 months' END AS reason
FROM vendors v
WHERE v.last_reviewed_at IS NULL
   OR strftime('%s', (SELECT value FROM meta WHERE key = 'as_of')) - strftime('%s', v.last_reviewed_at) > 365 * 86400;
