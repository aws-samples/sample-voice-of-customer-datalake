---
item: 7.113.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/spec-repair
reviewer: voc-eval/5
sha: ecce2e15e
tree: 2e2b44f292fb29116236b070d9512d22cffce962
---

## Reasons

Tests only: the dev mock e2e spec workspace-admin.spec.ts repaired (two locators scoped to their own status, the agents calls left out of a workspace-header check as they go in the deployment scope by design, one step pointed at the Deployment brand tab); no product route, store, data path, stack or user flow changed.
