---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_delete_that_is_not_a_discard_never_touches_the_lock
digest: 0a5ac6e551bdbb675f72a54690b15caccb4813f07f23e5041d58ff15db5f1f88
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_delete_that_is_not_a_discard_never_touches_the_lock
```

## Break

The delete job's page lock is held for any delete row except a discard naming no holder, so a plain (non-discard) delete takes and releases the migration lock under a made-up discard holder.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
--- a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
@@ -91,9 +91,9 @@
     ``lock_holder``); None for any other delete, and for a discard row that names no holder of its own workspace's
     (the handler fails that job before any sweep: ``NO_HOLDER``)."""
     holder = workspace_deletes.discard_lock_holder(row)
-    if not workspace_deletes.is_discard(row) or holder is None:
+    if workspace_deletes.is_discard(row) and holder is None:  # voc-eval break
         return None
-    return DiscardLock(table=table, holder=holder, time_left=time_left, now=now, sleep=sleep)
+    return DiscardLock(table=table, holder=holder or 'migration-discard-x', time_left=time_left, now=now, sleep=sleep)
 
 
 #: A discard's job row that names no lock holder of its own workspace's: failed before any sweep.
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py F         [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:227: in test_a_delete_that_is_not_a_discard_never_touches_the_lock
E   AssertionError: assert {'pk': 'MIGRA...2+00:00', ...} == {}
E     
E     Left contains 5 more items:
E     {'job_id': 'migration-discard-x',
E      'locked_at': '2026-12-10T12:00:03.539792+00:00',
E      'pk': 'MIGRATION#lock',
E      'released_at': '2026-12-10T12:00:04.005131+00:00',
E      'sk': 'LOCK'}
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_delete_that_is_not_a_discard_never_touches_the_lock
```

## Green

After `discard_lock.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 2.32s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 2.30s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 2.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_delete_that_is_not_a_discard_never_touches_the_lock`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, voc-eval3, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (5 hunks). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
