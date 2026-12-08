---
item: 7.432.00
change: exemption e2e no-user-flow 2f511e127d49
proposed_by: voc-mp-k
reviewer: voc-eval3/1
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

Agreed. The reason's digest is 2f511e127d49. Read against its commit: it changes M1's dry run alone (scripts/workspaces/migrate_default.py's families check and report, migration_families.py's forms), run from a checkout against a deployment by an operator, never by a person through the app. No route, Lambda, page or stack changes, so no e2e flow can reach it; its unit cases are its whole behaviour, each judged red on its own break.
