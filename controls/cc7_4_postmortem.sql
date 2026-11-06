-- control_id: CC7.4-POSTMORTEM
-- tsc_id: CC7.4
-- title: Identified incidents are responded to and learned from
-- rule: Every resolved incident has a postmortem recorded within 14 days of resolution.
-- exception: One row per resolved incident with no postmortem after 14 days, or a postmortem recorded later than 14 days.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT i.incident_id AS resource_id,
       CASE WHEN i.postmortem_at IS NULL THEN 'no postmortem 14 days after resolution'
            ELSE 'postmortem recorded after 14 days' END AS reason
FROM incidents i
WHERE i.resolved_at IS NOT NULL
  AND strftime('%s', COALESCE(i.postmortem_at, (SELECT value FROM meta WHERE key = 'as_of')))
      - strftime('%s', i.resolved_at) > 14 * 86400;
