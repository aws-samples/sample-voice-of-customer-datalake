---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed
digest: 405c5f94f7e0b614e3882f0962476714c171a5b91040eb3dc2ae25d907414e96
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `sent.may_have_committed = raised is not error` became `sent.may_have_committed = False  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -669,7 +669,7 @@
             raise
         except (ClientError, BotoCoreError) as raised:
             # Its own error raised again: confirmed after both reads. Any other: a confirming read failed.
-            sent.may_have_committed = raised is not error
+            sent.may_have_committed = False  # voc-eval3 break
             raise
         if repeat is not None:
             sent.may_have_committed = False  # another request's job: this request's hold is not its job's
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py F              [100%]
voc-datalake/lambda/shared/test/test_workspace_discard.py:264: in test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed
E   AssertionError: assert not '2026-12-10T12:00:00.444283+00:00'
E    +  where '2026-12-10T12:00:00.444283+00:00' = <built-in method get of dict object at 0xe8bf6c8b9e80>('released_at')
E    +    where <built-in method get of dict object at 0xe8bf6c8b9e80> = {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-discard-ws_01M9FX66XRVWGZWY8S8F74ZH1P#ab97045217de4fea8392d9574460dd39', 'locked_at': '2026-12-10T12:00:00.444283+00:00', ...}.get
FAILED voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `workspace_deletes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
