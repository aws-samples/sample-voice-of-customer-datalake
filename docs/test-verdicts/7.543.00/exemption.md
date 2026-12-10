---
item: 7.543.00
change: exemption e2e no-user-flow 395fe9d86822
proposed_by: voc-mp-h
reviewer: voc-eval2/1
sha: 90e5b3a68
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
---

## Reasons

Agreed. The reason's digest is 395fe9d86822. 7.543.00 is M3's delta for the projects, an operator's migration script step (`scripts/workspaces/migrate_copy.py`), with its test world (`lambda/shared/test/delta_projects_world.py`); its commit touches that script, its tests, docs and version fields only. No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 18 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 42 frozen at 90e5b3a68 (tree 054bc0894), in a scratch tree made equal to that tree.
