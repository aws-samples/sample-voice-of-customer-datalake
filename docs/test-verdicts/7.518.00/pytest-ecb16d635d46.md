---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_the_hard_delete_turned_off_since_the_review_refuses_the_apply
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_the_hard_delete_turned_off_since_the_review_refuses_the_apply
```

## Break

A deployment without the hard delete job is refused under the engineering scope's name instead of hard_delete_off.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -182,7 +182,7 @@
         (MARKED, lambda: store.mark_row() is not None),
         (FROZEN, lambda: store.freeze_row() is not None),
         (LOCK_HELD, held_by_another),
-        (HARD_DELETE_OFF, lambda: job_env(workspace_deletes.HARD_DELETE_ENV) != 'true'),
+        (ENGINEERING_SCOPE, lambda: job_env(workspace_deletes.HARD_DELETE_ENV) != 'true'),  # voc-eval break
         (ENGINEERING_SCOPE,
          lambda: job_env(ENGINEERING_WORKSPACE_ENV) == ws),
         # The discard reaches default's engineering copies only with -c discardWorkspace naming default's id: the job
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:248: in test_the_hard_delete_turned_off_since_the_review_refuses_the_apply
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:127: in _apply_refused
E   AssertionError: assert ('refused', '...eering_scope') == ('refused', 'hard_delete_off')
E     
E     At index 1 diff: 'engineering_scope' != 'hard_delete_off'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_the_hard_delete_turned_off_since_the_review_refuses_the_apply
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migrate_discard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]
========================= 1 passed, 1 warning in 0.50s =========================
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

`test_the_hard_delete_turned_off_since_the_review_refuses_the_apply`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, voc-eval3, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (red, but not at an assertion). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
