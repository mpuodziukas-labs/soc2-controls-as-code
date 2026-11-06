-- control_id: CC7.3-DECLARE
-- tsc_id: CC7.3
-- title: Security events are evaluated and recorded as incidents
-- rule: Every alert that triage dispositioned as an incident has an incident record.
-- exception: One row per incident-disposition alert with no matching incident.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT a.alert_id AS resource_id,
       'alert dispositioned as incident has no incident record' AS reason
FROM alerts a
WHERE a.disposition = 'incident'
  AND NOT EXISTS (SELECT 1 FROM incidents i WHERE i.alert_id = a.alert_id);
