-- control_id: CC8.1-CHANGE
-- tsc_id: CC8.1
-- title: Changes are authorized, tested and approved before release
-- rule: Every production deploy links to a change with passing tests and an approval made before the deploy by someone other than the author.
-- exception: One row per production deploy that fails any part of the rule. Staging deploys are out of scope.
-- mapping: criterion id per AICPA TSC 2017 (revised points of focus 2022); titles paraphrased; mapping, not an attestation
-- evidence: SYNTHETIC
SELECT d.deploy_id AS resource_id,
       CASE WHEN d.change_id IS NULL THEN 'deploy has no linked change'
            WHEN c.change_id IS NULL THEN 'linked change not found'
            WHEN c.approver IS NULL OR c.approved_at IS NULL THEN 'change not approved'
            WHEN c.approver = c.author THEN 'approver is the author'
            WHEN c.tests_passed <> 1 THEN 'tests did not pass'
            WHEN c.approved_at > d.deployed_at THEN 'deployed before approval'
       END AS reason
FROM deploys d
LEFT JOIN changes c ON c.change_id = d.change_id
WHERE d.environment = 'prod'
  AND (d.change_id IS NULL
       OR c.change_id IS NULL
       OR c.approver IS NULL OR c.approved_at IS NULL
       OR c.approver = c.author
       OR c.tests_passed <> 1
       OR c.approved_at > d.deployed_at);
