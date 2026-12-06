---
item: 7.369.00
change: kind feature -> plumbing
proposed_by: voc-mp-j/author
reviewer: 
sha: 
tree: 
---

## Reasons

Only the operator's migration script changes (scripts/workspaces/migrate_copy.py, migration_copy.py: a copy step, a table entry, a listing row, two refusal rules): no route, Lambda or stored row of the running deployment changes, and nothing a person sees. The step runs only by an operator during M2, as the earlier M2 copy steps.
