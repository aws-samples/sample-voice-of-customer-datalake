---
item: 7.129.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval/23
sha: 172101b46
tree: 6402f28d1908fbdc0e8dcad0a2b5e69ae9303a33
---

## Reasons

The release's first paragraph says no production behaviour change: the projects seam's RESOLVE flag is off in every deployment until the flip (3h-S12), so no person or API caller can reach a workspace's comment threads, and with no workspace every thread key is the deployment's DCOMMENTS partition and its series registry, exactly as before (pinned by test_with_the_seam_off_a_thread_lands_in_the_deployments_series_whatever_the_header, the seam-off list and delete cases and the routes' own suite, test_document_review_routes.py, which runs on the deployment's threads). The user-visible feature comes with the flip, which carries the e2e layer, as for 7.103.00, 7.106.00, 7.116.00 and 7.123.00.
