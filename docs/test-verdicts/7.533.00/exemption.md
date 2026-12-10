---
item: 7.533.00
change: exemption e2e no-user-flow 40d195df3c94
proposed_by: voc-mp-e/m3
reviewer: voc-eval3/1
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
---

## Reasons

Agreed. The reason's digest is 40d195df3c94. Read against b00a9ee68: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py) are an operator's script steps, and voc-retention's wait while the hold stands (jobs/retention/migration_hold.py, shared/migration_freeze.py held_until) is a scheduled job's. No deployment the e2e suites run against (the dev mock, the live site) has a cut-over's freeze, mark or hold, and none gets one: M3's run --apply and resume --apply stay refused from the command line. Every rule is held at the unit layer over moto and the scripts' recording stores, each red on a break of its own (57 of 57).
