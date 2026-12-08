---
item: 7.436.00
change: exemption e2e no-user-flow 85180873b711
proposed_by: voc-mp-h/author
reviewer: voc-eval3/1
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

Agreed. The reason's digest is 85180873b711. Read against its commit: the memory-imports and import-processed steps (scripts/workspaces/migrate_copy.py, migration_objects.py, migration_quiet.py), run from a checkout against a deployment by an operator, never by a person through the app. No route, Lambda, page or stack changes, so no e2e flow can reach it; its unit cases over moto are its whole behaviour, each judged red on its own break.
