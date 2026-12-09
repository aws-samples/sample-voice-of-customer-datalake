---
item: 7.489.00
change: exemption e2e no-user-flow 11241fd630fd
proposed_by: voc-mp-c/author
reviewer: voc-eval2/1
sha: 07e3d7e4e
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
---

## Reasons

Agreed. The reason's digest is 11241fd630fd. 7.489.00 is M3's delta for M2's radar-exa step, run by the same operator's migration script (`scripts/workspaces/migrate_copy.py`); its commit touches that script, its tests and docs only. No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 11 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 32 frozen at 07e3d7e4e (tree dac327d67), in a scratch tree made equal to that tree.
