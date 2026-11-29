---
item: 7.126.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval/20
sha: 73c55ea39
tree: e5d9f4eea0cd5864a9f77945072d6010b061f43b
---

## Reasons

The release's first paragraph says no production behaviour change: the projects seam's RESOLVE flag is off in every deployment until the flip (3h-S12), so no person or API caller can reach a workspace's document or persona delete, and with no workspace both deletes remove, record and mark exactly the deployment's rows and objects as before (pinned by test_with_the_seam_off_a_document_delete_is_the_deployments_whatever_the_header and test_with_the_seam_off_a_persona_delete_is_the_deployments_whatever_the_header, and the deletes' existing suites, which name the deployment). The user-visible feature comes with the flip, which carries the e2e layer, as for 7.116.00, 7.118.00 and 7.123.00.
