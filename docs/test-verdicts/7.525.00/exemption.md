---
item: 7.525.00
change: exemption e2e no-user-flow ba28fe3d7957
proposed_by: voc-mp-e/m3
reviewer: voc-eval2/1
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Agreed. The reason's digest is ba28fe3d7957. 7.525.00 is M3-5's opening, an operator's cut-over script step (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`, `migrate_open_writes.py`); its commit touches those scripts, their tests, docs and the linter's settings only. No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 26 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 38 frozen at ecf475a6b (tree 7b539b1bc), in a scratch tree made equal to that tree.
