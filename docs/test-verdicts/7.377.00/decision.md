---
item: 7.377.00
change: kind feature -> plumbing
proposed_by: voc-mp-j/author
reviewer: voc-eval/240
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
---

## Reasons

Only the operator's migration dry run changes (scripts/workspaces/migration_quiet.py, migrate_default.py: one more reading of quiescence, a declared blocker removed): no route, Lambda, role or stored row of the running deployment changes, and nothing a person sees. It runs only by an operator before the migration, as M1's other readings.

Agreed. Only the operator's dry run changes (scripts/workspaces/migration_quiet.py `import_files_waiting`, wired in migrate_default.py): it reads the import bucket and the import records, writes nothing, and nothing a person does or sees changes. Its unit tests hold each rule that tells a waiting file from an ingested one; there is no user flow for an e2e to drive.
