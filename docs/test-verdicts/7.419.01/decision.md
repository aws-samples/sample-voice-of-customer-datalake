---
item: 7.419.01
change: kind feature -> fix
proposed_by: voc-lead/t19
reviewer: 
sha: 
tree: 
---

## Reasons

A bug fix: the python and rust agent images build again on Node 26 (install-node.sh installs libatomic1). No new feature; its regression test pins the installer line, red before the fix. Proposed by voc-lead, not its author (voc-mp-e).
