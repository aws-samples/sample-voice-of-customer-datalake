---
item: 7.331.00
change: retire voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads nothing of voc-workspaces but a workspace's status: no claim partition there
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

7.605.00 (the route split, slice C3) retitled it: the email intake worker now reads the migration's freeze row and the cut-over's mark too (once moved, the deployment's aliases are default's), so "reads nothing of voc-workspaces but a workspace's status" no longer holds. What it pinned (no claim partition read there, every read held to its attributes) is covered by voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads no claim partition of voc-workspaces, every read there held to its attributes, and the exact reads by voc-datalake/lib/stacks/email-intake-workspaces.test.ts::email inbox: a workspace's mail (E2) > reads of voc-workspaces a workspace's status, the migration's freeze row and the cut-over's mark only, both registered in 7.605.00.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5). The old title is gone from email-intake-workspaces.test.ts: C3's worker reads the freeze row and the mark too, so "reads nothing of voc-workspaces but a workspace's status" no longer holds. Its two covering tests are in the file (lines 37 and 49) and registered under 7.586.00 (C3 at the train; working number 7.605.00): no claim partition read with every read held to its attributes, and the exact reads. Nothing 7.331.00 pinned is left unpinned.
