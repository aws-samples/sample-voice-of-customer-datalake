---
item: 7.538.00
change: exemption e2e no-user-flow 4f83fbf57f02
proposed_by: voc-mp-i/author
reviewer: voc-eval3/1
sha: 37139a4a83e6eec2ff176910fd5bbbbb97d55724
tree: 0531b4c53ac919973ba925cff6e893fb645e8f95
---

## Reasons

Agreed. The reason's digest is 4f83fbf57f02. Read against 37139a4a8: the change is inside voc-retention's erasure job (jobs/retention/runs.py take_rekey_key and spend_rekey_key, the REKEY# row with its TTL, handler.py) and the erasure route's job row (api/settings_handler.py: the erasure_id a restart within its scope carries). No page, control or flow changes; the job view gains the id only and never reads the key row. No e2e reaches voc-retention's erasure job. Every rule is held at the unit layer over moto, through the route and the job's handler, each red on a break of its own (14 of 14; its regression tests red with the fix reverted).
