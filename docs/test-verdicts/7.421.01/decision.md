---
item: 7.421.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/t20
reviewer: 
sha: 
tree: 
---

## Reasons

Tooling only: scripts/validate.test.mjs reads its CPU count when used, not at load. No product file, no change to validate.sh's own scheduling.
