---
item: 7.382.00
change: exemption e2e no-user-flow 91ac4a9487dc
proposed_by: voc-mp-k/author
reviewer: voc-eval3/1
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
---

## Reasons

Agreed. The reason's digest is 91ac4a9487dc. It changes `scripts/workspaces/migration_families.py`'s family table, which the operator's dry run and copy read, plus the docs, the CHANGELOG and the tests. migrate_copy.py's change is a comment. No route, screen, Lambda or stack is touched, so nothing a person uses reaches it, and its unit cases on `classify` are its whole behaviour: each red on its own family's break (voc-eval3 06:11).
