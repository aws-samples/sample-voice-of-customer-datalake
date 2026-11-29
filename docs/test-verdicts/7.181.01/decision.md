---
item: 7.181.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-g3
reviewer: voc-eval/86
sha: bbd5775da
tree: bb6ca413f5d51cb29f16d92393803bbbe61c5cfc
---

## Reasons

A fix of the roadmap gate program only: scripts/feature_gate/verdict.py adds the operator folders under voc-datalake/scripts/ (OPERATOR_FOLDERS: the scripts that change a deployment's data) to the product roots a break may edit, never the build, gate or mutation tooling beside them, with the same test and fixture exclusions; the refusal names the operator scripts. No product route, store, data path or stack changes, so there is no product behaviour for the registry's suites to test. Its tests are in scripts/feature_gate/test/test_verdict.py, run in the features: roadmap gate step.
