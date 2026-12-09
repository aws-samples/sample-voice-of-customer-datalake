---
item: 7.482.00
change: exemption e2e no-user-flow ef0d92f13163
proposed_by: voc-mp-b/author
reviewer: voc-eval/248
sha: 698db5706
tree: 24e83fc53cad32a17c126eb4da1c7d847a208ec9
---

## Reasons

Agreed. The reason's digest is ef0d92f13163. Read against its commit (e9b20f46f): no file under frontend/src or plugins changes; what changes is an operator's migration step (scripts/workspaces/migrate_copy.py with migration_families.py and migration_copy.py), run from a checkout. Its 8 unit tests are accepted.
