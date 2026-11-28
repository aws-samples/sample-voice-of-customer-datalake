---
item: 7.113.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/spec-repair
reviewer: voc-eval/9
sha: 5d6e3d252
tree: b176040737620a333117c01143079fa01e4e5e8a
---

## Reasons

Tests only: the dev mock e2e spec workspace-admin.spec.ts repaired (two locators scoped to their own status, the agents calls left out of a workspace-header check as they go in the deployment scope by design, one step pointed at the Deployment brand tab); no product route, store, data path, stack or user flow changed.
