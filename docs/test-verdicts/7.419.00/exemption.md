---
item: 7.419.00
change: exemption e2e no-user-flow 0853dec242a2
proposed_by: voc-mp-c/author
reviewer: voc-eval2/1
sha: c9289346d
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
---

## Reasons

Agreed. The reason's digest is 0853dec242a2. 7.419.00 changes two operator scripts only:
- `scripts/workspaces/migration_people.py` gains `deleted_project_links`, a reader of the review links registry and
  the projects' `META` rows;
- `scripts/workspaces/migrate_default.py` gains precondition 0's `no_deleted_project_links` check in M1's dry run.

Both are run from a checkout against a deployment. No route, page or API answer changes, and no browser test can
reach either. Below the browser, its 5 registered pytest tests run the reader on moto (and on mocks for its arguments
and its cap) and the dry run's own check on stand-in readers. Each was red at its own assertion on its rule's break,
then green 3x.

Judged on voc-lead's train 19, frozen at c9289346d (tree 167d148a), in a scratch tree checked out there.
