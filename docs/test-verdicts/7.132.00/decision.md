---
item: 7.132.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval/29
sha: 18532f0bd
tree: ebdb83af34524be0e0ad7ea3246206a6e212cb5f
---

## Reasons

The release's first paragraph says no production behaviour change: the projects seam's RESOLVE flag is off in every deployment until the flip (3h-S12), so no request makes a review link in a workspace and no DOCSHARE routing row names one; the link routes, the reviewer routes and the board's sign-up trigger therefore read the deployment's links exactly as before, and a deployment's link reads no workspace status (pinned by test_with_the_seam_off_a_link_is_the_deployments_whatever_the_header, test_a_deployments_link_never_reads_a_workspace_status, test_a_deployments_link_sends_the_one_get_it_always_sent and the routes' own suites on the deployment's links). The trigger role's added reads change no answer while no workspace link exists. The user-visible feature comes with the flip, which carries the e2e layer, as for 7.103.00, 7.106.00, 7.116.00, 7.123.00 and 7.127.00.
