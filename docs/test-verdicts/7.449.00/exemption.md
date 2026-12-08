---
item: 7.449.00
change: exemption e2e no-user-flow 9b7a15ffc58a
proposed_by: voc-lead/t27
reviewer: voc-eval2/1
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
---

## Reasons

Agreed. The reason's digest is 9b7a15ffc58a. 7.449.00 is M3-4's review links' route (`scripts/workspaces/migration_routes.py`): part of the migration's operator scripts, run by M3's
runner from a checkout against a deployment under the freeze. No route, page, Lambda or API answer changes, so no
browser flow can reach it. Below the browser, its 14 registered pytest tests (test_migration_routes_links.py) drive the code itself, on
moto or a recording stand-in. Each was red at its own assertion on a break of its rule, restored byte for byte, then
green 3x.

Judged on voc-lead's train 27, frozen at a38210c7d (tree 65a450f7), in a scratch tree checked out there.
