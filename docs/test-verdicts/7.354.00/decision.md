---
item: 7.354.00
change: kind feature -> plumbing
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

No behaviour anyone sees changes: no route writes a workspace prototype before the flip (RESOLVE off), so the erasure's workspace walk finds no stored form id to read, and the deployment's walk sends the same key-only Query as before (pinned by test_every_deployment_query_reads_only_what_iam_allows). The rest is test-only.
