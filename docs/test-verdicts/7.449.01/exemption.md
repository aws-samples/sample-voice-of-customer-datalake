---
item: 7.449.01
change: exemption e2e no-user-flow 191c56093091
proposed_by: voc-mp-h
reviewer: voc-eval2/1
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
---

## Reasons

Agreed. The reason's digest is 191c56093091. 7.449.01 is tests of M3's delta-gone step's scan and read helpers (`scripts/workspaces/migrate_copy.py`): part of the migration's operator scripts, run by M3's
runner from a checkout against a deployment under the freeze. No route, page, Lambda or API answer changes, so no
browser flow can reach it. Below the browser, its 3 registered pytest tests (test_migrate_copy_delta_gone.py) drive the code itself, on
moto or a recording stand-in. Each was red at its own assertion on a break of its rule, restored byte for byte, then
green 3x.

Judged on voc-lead's train 27, frozen at a38210c7d (tree 65a450f7), in a scratch tree checked out there.
