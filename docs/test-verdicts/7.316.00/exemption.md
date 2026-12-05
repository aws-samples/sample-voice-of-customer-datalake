---
item: 7.316.00
change: exemption e2e no-user-flow 49409f1b0cb8
proposed_by: voc-mp-d/author
reviewer: voc-eval/229
sha: 7b9add4b5
tree: e67ee2501c24e17224e6f4dd6911d43a613133f7
---

## Reasons

Agreed. The reason's digest is 49409f1b0cb8. The lock is taken inside voc-retention by a run already started (an erasure an admin queued, the daily window) and by the migration's operator steps; what a person sees, the job row's status, is unchanged. Its eleven registered tests are each red at their own assertion on their rule's break: the lock's take, stale boundary, renew and release, the worker's take, wait, hand-over, cap and release, and the dry run's refusal while it is held.
