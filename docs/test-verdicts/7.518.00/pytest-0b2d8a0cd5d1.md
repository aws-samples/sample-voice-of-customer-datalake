---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed
digest: 40fb669bff340ea589729a43c8cf402c297d29f4152e45a298e3b9ffd2e92301
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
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
@@ -663,7 +663,7 @@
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

The test file run on this break; its section, red at its own assertion:

```
_ TestTheDiscard.test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed _
voc-datalake/lambda/shared/test/test_workspace_discard.py:264: in test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed
    assert not lock.get('released_at')
E   AssertionError: assert not '2026-12-09T12:00:02.589332+00:00'
E    +  where '2026-12-09T12:00:02.589332+00:00' = <built-in method get of dict object at 0xf65fc9a6d740>('released_at')
E    +    where <built-in method get of dict object at 0xf65fc9a6d740> = {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-discard-ws_01M9DASJ0THA71J7X6QYTADKJH#995bc74787624190a7f449ffc8609127', 'locked_at': '2026-12-09T12:00:02.589332+00:00', ...}.get

FAILED voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed
========================= 1 failed, 30 passed in 3.10s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.48s ===============================
```

## Reasons

`test_a_failure_whose_confirming_read_fails_keeps_the_lock_the_transaction_may_have_committed`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
