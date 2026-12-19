---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_finished_delete_of_default_is_not_running
digest: a7643863708a0eb2a7aaab916a12f76c98de95327b3079790a55fba421e5dec1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_finished_delete_of_default_is_not_running
```

## Break

In `voc-datalake/scripts/workspaces/migrate_discard.py`, `_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED)` became `_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED, 'cancelled')  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -127,7 +127,7 @@
     '(POST /platform/workspaces/{ws}/delete/resume). No such row: nothing was requested; run the apply again (a '
     'migration lock this request kept frees itself an hour after it was taken)')
 #: A delete job's statuses that are not finished (shared/workspace_deletes.py).
-_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED)
+_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED, 'cancelled')  # voc-eval3 break
 #: The report's fields an applied run's record keeps: what the run did and who reviewed it, never a report's content.
 RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'operator', 'reviewer',
                      'legal_basis', 'report_sha256', 'job_status')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:210: in test_a_finished_delete_of_default_is_not_running
E   AssertionError: assert 'refused' == 'ready'
E     
E     - ready
E     + refused
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheDryRun::test_a_finished_delete_of_default_is_not_running
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

`test_a_finished_delete_of_default_is_not_running`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
