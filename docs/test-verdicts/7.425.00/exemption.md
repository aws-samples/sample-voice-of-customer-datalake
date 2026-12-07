---
item: 7.425.00
change: exemption e2e no-user-flow b2825cfe7132
proposed_by: voc-mp-k
reviewer: voc-eval/248
sha: 78db8383a
tree: fec66c024745b916069af4747e3ebaeb56e71661
---

## Reasons

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. The reason's digest is b2825cfe7132. Read against its commit: M1's dry run (migration_quiet.py `job_runs_live`, migrate_default.py's wired reader) and shared/scheduled_runs.py's reader, used by M1 only; no route, page or stack changes, so no flow a person can drive changes. Its 6 registered unit tests are each accepted red at their own assertion (the 15-minute cap, the start cap, an ended row counted, the reader past its cap, `job_runs` not a kind of work).
