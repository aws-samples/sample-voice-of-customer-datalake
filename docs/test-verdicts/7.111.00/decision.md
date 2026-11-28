---
item: 7.111.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-vitest
reviewer: voc-eval/2
sha: e5f7803d6f617ab2729079477e34791569380bed
tree: c975e27bf14108a3a23775efa75fd2548ca2052f
---

## Reasons

Tooling only: a fix of the roadmap gate program (scripts/feature_gate/resolve.py command), with no product route, store, data path, stack or user flow changed; its test lives in the gate program own suite, outside the product test roots, run by the features step.
