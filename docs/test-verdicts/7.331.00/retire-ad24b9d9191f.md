---
item: 7.331.00
change: retire voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads nothing of voc-workspaces but a workspace's status: no claim partition there
proposed_by: voc-mp-d/author
reviewer: 
sha: 
tree: 
---

## Reasons

7.605.00 (the route split, slice C3) retitled it: the email intake worker now reads the migration's freeze row and the cut-over's mark too (once moved, the deployment's aliases are default's), so "reads nothing of voc-workspaces but a workspace's status" no longer holds. What it pinned (no claim partition read there, every read held to its attributes) is covered by voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads no claim partition of voc-workspaces, every read there held to its attributes, and the exact reads by voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads of voc-workspaces a workspace's status, the migration's freeze row and the cut-over's mark only, both registered in 7.605.00.
