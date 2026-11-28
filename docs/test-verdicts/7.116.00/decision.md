---
item: 7.116.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval/9
sha: 5d6e3d252
tree: 30bf28b7e632af812e6c9c5f3033ef307118faeb
---

## Reasons

The release's first paragraph says no production behaviour change: the projects seam's RESOLVE flag is off in every deployment until the flip (3h-S12), so no person or API caller can reach a workspace's decision routes, and with no workspace the create and the edit write exactly the deployment's rows as before (pinned by test_with_the_seam_off_a_decision_is_created_in_the_deployments_project_whatever_the_header and test_with_the_seam_off_a_decision_is_edited_in_the_deployments_project_whatever_the_header). The user-visible feature comes with the flip, which carries the e2e layer, as for 7.103.00 and 7.106.00.
