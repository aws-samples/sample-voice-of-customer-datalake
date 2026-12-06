---
item: 7.375.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/1
reviewer: voc-eval/240
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
---

## Reasons

Tests only: 7.373.00 to 7.375.00's tests take shared helpers instead of copying them (jscpd), the freeze read's IAM condition is one test constant, and test_freeze_skips.py gives the deployment's second session its own id. No product code, route, grant or stored shape changes; no assertion changes.

Agreed. Tests and test support only: the M3s tests share their helpers (jscpd's clones gone), the scanner's frozen test gives the deployment's second session its own id (voc-eval's 05:32), and an IAM condition constant moves into lib/test-support/iam-statements.ts. No product line changes, so no unit, e2e or regression test could observe it; the tests it reshapes are recorded under their own items.
