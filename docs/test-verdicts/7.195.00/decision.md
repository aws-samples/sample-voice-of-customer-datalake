---
item: 7.195.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: b25731f33
tree: 1a5bc75d93f88480f8af3c73408bcd8aa81487ab
---

## Reasons

The release's first paragraph says no production behaviour change: the projects seam's RESOLVE flag is off in every deployment until the flip (3h-S12), so the request's scope is always the deployment's: _started_assist writes the deployment's job row and names no workspace in its event, the caller's category scope is read against the deployment's configuration, and the worker's run receives no workspace, so its project, feedback window, labels and product context are the deployment's exactly as before (pinned by test_with_the_seam_off_an_assist_is_the_deployments_whatever_the_header, test_the_deployments_assist_prompts_with_the_deployments_feedback_and_context and test_without_a_workspace_the_window_is_the_deployments_as_before). The feedback readers' new required keyword changes no read for a caller that names the deployment. The user-visible feature comes with the flip, which carries the e2e layer, as for 7.103.00 through 7.139.00.
