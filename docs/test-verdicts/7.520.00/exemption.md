---
item: 7.520.00
change: exemption e2e no-user-flow df051d9a3564
proposed_by: voc-mp-g/author
reviewer: voc-eval/248
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
---

## Reasons

Agreed. The reason's digest is df051d9a3564. What changes is feedback_boards B5: M2's `feature-boards` step of the operator's migration script (scripts/workspaces/migrate_copy.py, migration_feature_boards.py), run from a shell, and the retention worker's board re-key dropping a copy's markers (lambda/jobs/retention/boards_rekey.py, an asynchronous job, and one constant in shared/migration_writes.py). The commit (14c8adefe) changes no page, route or control and no API answer a person reads, so no browser flow reaches it; its accepted unit tests run the real step on moto and read the copies back through the boards' own stores, default's hard delete and the erasure, and the D5 fix's re-key test. Reviewed for voc-eval2, whose platform-only review of the same reason closed no gap.
