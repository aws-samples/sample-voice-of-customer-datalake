---
item: 7.372.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: 6aea60dc27e9221ffe66262a893c7d8ee548f02f
tree: b426de21797f88623dae38c464adb8a26f144653
---

## Reasons

No behaviour anyone sees changes: one IAM tightening of a grant no route uses before the flip (RESOLVE off), the put held to the four attributes claim_lookup already writes (pk, sk, workspace_id, created_at), so its request is unchanged and still allowed (test_workspace_routing.py ties the two).
