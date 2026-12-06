---
item: 7.376.00
change: kind feature -> plumbing
proposed_by: voc-mp-j/author
reviewer: voc-eval/240
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
---

## Reasons

Only the operator's migration script changes (scripts/workspaces/migrate_copy.py, migration_families.py: refusal rules, a ttl form, one page guard per step): no route, Lambda or stored row of the running deployment changes, and nothing a person sees. The steps run only by an operator during M2.

Agreed. Only the operator's migration script changes (scripts/workspaces/migrate_copy.py's memory and conversations rules and its page guard, migration_families.py's marker form): no route, Lambda, grant or stored row of the running deployment, and nothing a person does or sees. Its unit tests hold each refusal and the ids' reads; there is no user flow for an e2e to drive.
