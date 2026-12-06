---
item: 7.369.00
change: kind feature -> plumbing
proposed_by: voc-mp-j/author
reviewer: voc-eval/238
sha: f926448db
tree: 72706d64348afb92514d4d21b027380eda0b4823
---

## Reasons

Only the operator's migration script changes (scripts/workspaces/migrate_copy.py, migration_copy.py: a copy step, a table entry, a listing row, two refusal rules): no route, Lambda or stored row of the running deployment changes, and nothing a person sees. The step runs only by an operator during M2, as the earlier M2 copy steps.

Agreed. Only the operator's migration script changes (scripts/workspaces/migrate_copy.py's `conversations` step, its member check and its `USER#` rule; migration_copy.py's partition attribute and `CONVERSANTS` listing for voc-conversations): no route, Lambda, grant or stored row of the running deployment, and nothing a person does or sees. The step runs only by an operator during M2; its unit tests hold the copy, the listing order and each refusal, and there is no user flow for an e2e to drive.
