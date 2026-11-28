---
item: 7.119.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-base
reviewer: voc-eval/11
sha: 31cd8ce0d
tree: 762cb7edd5a81bb758a963369c4c7522cf93f573
---

## Reasons

Tooling only: a fix of the roadmap gate program (scripts/feature_gate/gitio.py read_base), with no product route, store, data path, stack or user flow changed; its test lives in the gate program own suite, outside the product test roots, run by the features step.
