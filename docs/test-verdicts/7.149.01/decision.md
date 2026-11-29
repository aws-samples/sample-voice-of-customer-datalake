---
item: 7.149.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/features-step
reviewer: voc-eval/48
sha: b652ae2a1
tree: b81303db773c8601c13064d74ab173a47fe2d811
---

## Reasons

A fix of the validate tooling (scripts/validate.sh's features step and the new scripts/feature-gate-step.sh). No product route, store, data path or stack changes, so there is no product behaviour for the registry's suites to test. Its tests, scripts/feature-gate-step.test.mjs, run in the node: validate.sh scheduling step.
