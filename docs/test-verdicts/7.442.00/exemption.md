---
item: 7.442.00
change: exemption e2e no-user-flow 7f2e1f7fbf02
proposed_by: voc-lead/t26
reviewer: voc-eval2/1
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

Agreed. The reason's digest is 7f2e1f7fbf02. 7.442.00 is M3-4's voice sessions' route: a step of the migration's operator scripts
(`scripts/workspaces/`), run by M3's runner from a checkout against a deployment under the freeze. No route, page,
Lambda or API answer changes, so no browser flow can reach it. Below the browser, its 12 registered pytest tests
(test_migration_routes_voice.py) drive the step's own code on moto. Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 26, frozen at 296ec03c9 (tree 61b26226), in a scratch tree checked out there.
