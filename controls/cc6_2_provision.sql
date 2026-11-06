-- control_id: CC6.2-PROVISION
-- tsc_id: CC6.2
-- title: Access is provisioned only after authorization
-- rule: Every access grant links to an approved request for the same user, approved by someone other than the grantee, before the grant was made.
-- exception: One row per grant that fails any part of the rule.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT r.grant_id AS resource_id,
       CASE WHEN r.request_id IS NULL THEN 'grant has no request'
            WHEN q.request_id IS NULL THEN 'linked request not found'
            WHEN q.status <> 'approved' OR q.approved_at IS NULL OR q.approver IS NULL THEN 'request not approved'
            WHEN q.user_id <> r.user_id THEN 'request belongs to another user'
            WHEN q.approver = r.user_id THEN 'request approved by the grantee'
            WHEN q.approved_at > r.granted_at THEN 'granted before approval'
       END AS reason
FROM roles r
LEFT JOIN access_requests q ON q.request_id = r.request_id
WHERE r.request_id IS NULL
   OR q.request_id IS NULL
   OR q.status <> 'approved' OR q.approved_at IS NULL OR q.approver IS NULL
   OR q.user_id <> r.user_id
   OR q.approver = r.user_id
   OR q.approved_at > r.granted_at;
