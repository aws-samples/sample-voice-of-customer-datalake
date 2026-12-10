---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_delete_job_whose_engineering_table_is_another_ids_is_refused_too
digest: 61f67f514e718d2f5a2deda726d11c0a81c50f590975065a9cc84d618c00e7bc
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_delete_job_whose_engineering_table_is_another_ids_is_refused_too
```

## Break

A delete job whose engineering grant names another id is no longer refused as engineering copies unreached: only a job with no engineering table is, and the other-id case is refused under the engineering scope's name instead.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -188,7 +188,8 @@
         # The discard reaches default's engineering copies only with -c discardWorkspace naming default's id: the job
         # then holds its engineering table and that one id (lib/utils/discard-workspace.ts); another id's reaches
         # only that id.
-        (ENGINEERING_COPIES, lambda: store.engineering_deployed() and (
+        (ENGINEERING_COPIES, lambda: store.engineering_deployed() and not job_env(ENGINEERING_TABLE_ENV)),
+        (ENGINEERING_SCOPE, lambda: store.engineering_deployed() and (  # voc-eval break
             not job_env(ENGINEERING_TABLE_ENV) or job_env(workspace_deletes.DISCARD_ENGINEERING_ENV) != ws)),
         (DELETE_RUNNING, lambda: (store.delete_job(ws) or {}).get('status') in _UNFINISHED),
     )
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:178: in test_a_delete_job_whose_engineering_table_is_another_ids_is_refused_too
E   AssertionError: assert ('refused', '...eering_scope') == ('refused', '...es_unreached')
E     
E     At index 1 diff: 'engineering_scope' != 'engineering_copies_unreached'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_delete_job_whose_engineering_table_is_another_ids_is_refused_too
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

-c engineeringWorkspace naming another id gives the job a table that reaches only that id's copies, never default's: refused as unreached (the review's finding on 7.518.00's rebuild). Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, voc-eval3, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (break text found 0 times). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
