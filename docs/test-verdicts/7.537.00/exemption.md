---
item: 7.537.00
change: exemption e2e no-user-flow 637d09d45795
proposed_by: voc-mp-j/author
reviewer: voc-eval2/1
sha: 37139a4a8
tree: 0531b4c53ac919973ba925cff6e893fb645e8f95
---

## Reasons

Agreed. The reason's digest is 637d09d45795. 7.537.00 is M4's rollback, an operator's command (`scripts/workspaces/migrate_rollback.py rollback`, `migration_unroute.py`, and the cut-over's wait made public in `migrate_cutover.py`), refused with `--apply` until M3-3b's comparison lands; its commit touches those scripts, their tests, docs, the registry and version fields only. No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 37 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 40 frozen at 37139a4a8 (tree 0531b4c53), in a scratch tree made equal to that tree.
