-- control_id: CC7.2-TRIAGE
-- tsc_id: CC7.2
-- title: Anomalies and security events are monitored and acted on
-- rule: Every alert is triaged within its severity SLA: critical 1 hour, high 4 hours, medium 24 hours, low 72 hours.
-- exception: One row per alert triaged after its SLA, or untriaged with the SLA already elapsed.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT a.alert_id AS resource_id,
       CASE WHEN a.triaged_at IS NULL THEN 'untriaged and SLA elapsed'
            ELSE 'triaged after SLA' END AS reason
FROM alerts a
WHERE strftime('%s', COALESCE(a.triaged_at, (SELECT value FROM meta WHERE key = 'as_of')))
      - strftime('%s', a.raised_at)
      > CASE a.severity
          WHEN 'critical' THEN 3600
          WHEN 'high' THEN 4 * 3600
          WHEN 'medium' THEN 24 * 3600
          ELSE 72 * 3600
        END;
