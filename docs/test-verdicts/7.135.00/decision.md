---
item: 7.135.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: fc9db36c6270598e1aa3d947dc082c57735a2485
tree: d9e07ba2d41aa4832aec5986864521952d86c5b4
---

## Reasons

A bug fixed: the product extract's limit promised at most 1 a minute, but it counted the UTC calendar minute, so extracts at 12:00:59.9 and 12:01:00.1 both passed. It is now a rolling 60 s (the project's last extract time, written in the same transaction as the daily counts). No new route, table, index, IAM or UI; the 429 is unchanged. Its proof is a regression test of the route, red before the fix (a 202).
