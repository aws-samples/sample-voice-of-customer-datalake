---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_an_export_or_an_erasure_of_default_refuses_and_frees_the_migration_lock[erasure]
digest: 8443b3d8809690540a72977a812792067cecb3f1f7d254ec630c48bd50a6c5db
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_an_export_or_an_erasure_of_default_refuses_and_frees_the_migration_lock[erasure]'
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `if not sent.may_have_committed:` became `if False:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -628,7 +628,7 @@
         # a failure ``_after_failed_request`` confirmed, or its answer of another request's job); one that may have
         # committed (its confirming read failed, or the invoke after the commit) keeps it for its job, stale after
         # ``STALE_AFTER`` if the job never starts.
-        if not sent.may_have_committed:
+        if False:  # voc-eval3 break
             # Quietly: a failed release (stale after STALE_AFTER) must not hide the request's own error.
             release_quietly(functools.partial(migration_lock.release, aggregates, holder_id, now), 'migration discard')
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py F              [100%]
voc-datalake/lambda/shared/test/test_workspace_discard.py:194: in test_an_export_or_an_erasure_of_default_refuses_and_frees_the_migration_lock
voc-datalake/lambda/shared/test/test_workspace_discard.py:85: in _lock_free_of_the_discard
E   AssertionError: assert (not True or None)
E    +  where True = <function is_discard_holder at 0xea917c5d7530>('migration-discard-ws_01M9JFJXYZJQX5Q00CCF7XC0R4#26dc9b8ba72e41fba3cc97101d2b20a3', 'ws_01M9JFJXYZJQX5Q00CCF7XC0R4')
E    +    where <function is_discard_holder at 0xea917c5d7530> = deletes.is_discard_holder
E    +    and   'migration-discard-ws_01M9JFJXYZJQX5Q00CCF7XC0R4#26dc9b8ba72e41fba3cc97101d2b20a3' = <built-in method get of dict object at 0xea9179ffa2c0>('job_id')
E    +      where <built-in method get of dict object at 0xea9179ffa2c0> = {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-discard-ws_01M9JFJXYZJQX5Q00CCF7XC0R4#26dc9b8ba72e41fba3cc97101d2b20a3', 'locked_at': '2026-12-11T12:00:00.485434+00:00'}.get
E    +    and   'ws_01M9JFJXYZJQX5Q00CCF7XC0R4' = World(workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), default='ws_01M9JFJXYZJQX5Q00CCF7XC0R4', invoke=<MagicMock id='257910540280768'>).default
E    +  and   None = <built-in method get of dict object at 0xea9179ffa2c0>('released_at')
FAILED voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_an_export_or_an_erasure_of_default_refuses_and_frees_the_migration_lock[erasure]
```

## Green

After `workspace_deletes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_an_export_or_an_erasure_of_default_refuses_and_frees_the_migration_lock`: as its name says. This case: `erasure`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
