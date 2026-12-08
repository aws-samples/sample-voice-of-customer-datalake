---
item: 7.434.00
change: exemption e2e no-user-flow 5c655a22df82
proposed_by: voc-lead/author
reviewer: voc-eval/248
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

Agreed. The reason's digest is 5c655a22df82. Read against its commit (cdee12496): the code it changes is the operator's M2 radar step (scripts/workspaces/migration_radar.py `is_brand`), plus TENETS.md and the version records; no route, page, stack or Lambda changes, so no flow a person can drive changes. Its 4 registered unit tests are each accepted red at their own assertion (the ASCII-only check, the cut tail refused, a '-_-' tail refused, a case-folded key taken).
