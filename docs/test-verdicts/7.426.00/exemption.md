---
item: 7.426.00
change: exemption e2e no-user-flow 58d3c5a2de74
proposed_by: voc-mp-k
reviewer: voc-eval/248
sha: 78db8383a
tree: fec66c024745b916069af4747e3ebaeb56e71661
---

## Reasons

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. The reason's digest is 58d3c5a2de74. Read against its commit: only M1's schedules check changes (migration_quiet.py `cleared_schedules` and its notes); the retention window's deferral and the trial expiry's reach are existing code its tests pin. No route, page or stack changes. Its 8 registered unit tests are each accepted red at their own assertion (the two rules named apart, the check's note, the schedule's logical id, the skip unmarked, the daily window waiting, a later invocation running under the lock, the trial role widened, default made with a trial).
