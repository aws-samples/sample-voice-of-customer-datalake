---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_a_reviewer_who_is_missing_or_the_operator_is_refused[ ARN:AWS:IAM::111122223333:ROLE/OPERATOR ]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_a_reviewer_who_is_missing_or_the_operator_is_refused[ ARN:AWS:IAM::111122223333:ROLE/OPERATOR ]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_discard.py`, `(ENGINEERING_COPIES, lambda: store.engineering_deployed() and (` became `(ENGINEERING_COPIES, lambda: True and (  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -188,7 +188,7 @@
         # The discard reaches default's engineering copies only with -c discardWorkspace naming default's id: the job
         # then holds its engineering table and that one id (lib/utils/discard-workspace.ts); another id's reaches
         # only that id.
-        (ENGINEERING_COPIES, lambda: store.engineering_deployed() and (
+        (ENGINEERING_COPIES, lambda: True and (  # voc-eval3 break
             not job_env(ENGINEERING_TABLE_ENV) or job_env(workspace_deletes.DISCARD_ENGINEERING_ENV) != ws)),
         (DELETE_RUNNING, lambda: (store.delete_job(ws) or {}).get('status') in _UNFINISHED),
     )
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:278: in test_a_reviewer_who_is_missing_or_the_operator_is_refused
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:99: in _reviewed
E   AssertionError: assert 'refused' == 'ready'
E     
E     - ready
E     + refused
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_a_reviewer_who_is_missing_or_the_operator_is_refused[ ARN:AWS:IAM::111122223333:ROLE/OPERATOR ]
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`111122223333:ROLE/OPERATOR ]`: as its name says. This case: ` ARN:AWS:IAM::111122223333:ROLE/OPERATOR `. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (33 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
