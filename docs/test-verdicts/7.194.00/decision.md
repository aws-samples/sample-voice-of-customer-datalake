---
item: 7.194.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: 5d114b8f9
tree: 49953510d5275323eb1bbd0a3bfd2e285b99d4b3
---

## Reasons

The release's first paragraph says no production behaviour change: the projects seam's RESOLVE flag is off in every deployment until the flip (3h-S12), so the request's scope is always the deployment's, _started_job writes the deployment's job row and _job_event names no workspace (exactly its fields), the job list and status read the deployment's rows, and a plan's project-job wait reads the deployment's job (pinned by test_with_the_seam_off_a_jobs_read_is_the_deployments_whatever_the_header, test_with_the_seam_off_an_extract_starts_the_deployments_job_whatever_the_header, test_with_the_seam_off_a_workspace_plans_project_job_wait_reads_the_deployments_job and test_a_deployment_requests_job_event_names_no_workspace). The worker's per_workspace opt-in changes nothing for an event that names no workspace. The generator role's text read becomes one pattern, *projects/*/product_docs/extracted/*, which reaches the deployment's sources' text as before and a workspace's under ws/{id}/projects/, which no deployment job reads. The user-visible feature comes with the flip, which carries the e2e layer, as for 7.103.00, 7.106.00, 7.123.00, 7.127.00 and 7.131.00.
