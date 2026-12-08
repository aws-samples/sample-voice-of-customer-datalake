---
item: 7.447.00
change: exemption e2e no-user-flow 1c9129f02c2a
proposed_by: voc-mp-b/author
reviewer: voc-eval3/1
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
---

## Reasons

Agreed. The reason's digest is 1c9129f02c2a. Read against its commit: M2's email-intake and email-intake-dedupe steps (scripts/workspaces/migrate_copy.py, migration_copy.py's listing, migration_families.py's forms), run from a checkout against a deployment by an operator, never by a person through the app. No route, Lambda, page or stack changes, so no e2e flow can reach it; its unit cases over moto are its whole behaviour, each judged red on its own break.
