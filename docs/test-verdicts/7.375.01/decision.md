---
item: 7.375.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/1
reviewer: 
sha: 
tree: 
---

## Reasons

Tests only: 7.373.00 to 7.375.00's tests take shared helpers instead of copying them (jscpd), the freeze read's IAM condition is one test constant, and test_freeze_skips.py gives the deployment's second session its own id. No product code, route, grant or stored shape changes; no assertion changes.
