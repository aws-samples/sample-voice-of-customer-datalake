---
item: 7.411.00
change: exemption e2e no-user-flow 0d54500528b3
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
---

## Reasons

Agreed. The reason's digest is 0d54500528b3. The library step (migration_library.py) and M1's stepped prefixes. Read against its commit: it changes the migration's operator scripts (scripts/workspaces/: migrate_copy.py's step, its guard and its rules modules) and their tests, run from a checkout against a deployment by an operator, never by a person through the app. No route, Lambda, page or stack changes, so no e2e flow can reach it, and its unit cases on the step's real script over moto are its whole behaviour, each judged red on its own break.
