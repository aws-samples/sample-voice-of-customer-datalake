---
item: 7.162.01
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/gate-g1g2
reviewer: voc-eval/61
sha: 1f5d189d8
tree: 7908c08bed9973590d02dd8e2825d8f9471bbc49
---

## Reasons

A fix of the roadmap gate program only: scripts/feature_gate/checks.py and gitio.py (a break file absent at the verdict sha counts when git index holds it as a regular file, gitio.staged_file), resolve.py (the CDK suite pinned command runs from voc-datalake with validate.sh 30 s timeouts), and their tests. No product route, store, data path or stack changes, so there is no product behaviour for the registry suites to test. Its tests are in scripts/feature_gate/test (test_cli.py, test_resolve.py), run in the features: roadmap gate step.
