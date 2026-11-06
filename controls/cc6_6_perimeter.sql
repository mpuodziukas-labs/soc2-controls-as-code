-- control_id: CC6.6-PERIMETER
-- tsc_id: CC6.6
-- title: Threats from outside the system boundary are addressed
-- rule: Every high or critical perimeter alert is resolved within 7 days of being raised.
-- exception: One row per such alert that is unresolved after 7 days or was resolved later than 7 days.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT a.alert_id AS resource_id,
       CASE WHEN a.resolved_at IS NULL THEN 'perimeter alert unresolved after 7 days'
            ELSE 'perimeter alert resolved after 7 days' END AS reason
FROM alerts a
WHERE a.source = 'perimeter'
  AND a.severity IN ('high', 'critical')
  AND strftime('%s', COALESCE(a.resolved_at, (SELECT value FROM meta WHERE key = 'as_of')))
      - strftime('%s', a.raised_at) > 7 * 86400;
