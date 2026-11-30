---
item: 7.203.00
change: kind feature -> plumbing
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 2946933c0
tree: 1b5d36b23647daa32219ea40230de68429f572bb
---

## Reasons

Least-privilege plumbing (voc-eval2's note on 7.194.00): the document generator's product-source read named a leading-wildcard pattern; it now names the deployment's and a workspace's key shapes apart, and the shared memory recall's duplicate kms:Decrypt is left out for this role so its inline policy stays under 70%. No user-facing behaviour, route, screen or stored data changes; what the extract reads is unchanged. Pinned by 3 CDK tests (2 red first).
