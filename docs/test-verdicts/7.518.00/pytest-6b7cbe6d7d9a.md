---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_an_unexpected_error_before_the_transaction_frees_the_lock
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_an_unexpected_error_before_the_transaction_frees_the_lock
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `if not sent.may_have_committed:` became `if False:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -620,7 +620,7 @@
         # The lock goes with a request that cannot have committed (anything raised before its transaction was sent,
         # or after a failure ``_after_failed_request`` confirmed); one that may have (its confirming read failed, or
         # the invoke after the commit) keeps it for its job, stale after ``STALE_AFTER`` if the job never starts.
-        if not sent.may_have_committed:
+        if False:  # voc-eval3 break
             # Quietly: a failed release (stale after STALE_AFTER) must not hide the request's own error.
             release_quietly(lambda: migration_lock.release(aggregates, holder_id, now), 'migration discard')
         raise
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheDiscard.test_an_unexpected_error_before_the_transaction_frees_the_lock _
voc-datalake/lambda/shared/test/test_workspace_discard.py:278: in test_an_unexpected_error_before_the_transaction_frees_the_lock
    assert world.lock().get('released_at')
E   AssertionError: assert None
E    +  where None = <built-in method get of dict object at 0xff9754cd4b40>('released_at')
E    +    where <built-in method get of dict object at 0xff9754cd4b40> = {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-discard-ws_01M9DASJ3K69G8E7XJRP8PH3V7#bd7597d2726b4e099d69f57e9e39d770', 'locked_at': '2026-12-09T12:00:02.678466+00:00'}.get
E    +      where {'pk': 'MIGRATION#lock', 'sk': 'LOCK', 'job_id': 'migration-discard-ws_01M9DASJ3K69G8E7XJRP8PH3V7#bd7597d2726b4e099d69f57e9e39d770', 'locked_at': '2026-12-09T12:00:02.678466+00:00'} = lock()
E    +        where lock = World(workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), default='ws_01M9DASJ3K69G8E7XJRP8PH3V7', invoke=<MagicMock id='281025532366528'>).lock

FAILED voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_an_unexpected_error_before_the_transaction_frees_the_lock
========================= 6 failed, 25 passed in 3.00s =========================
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

============================== 1 passed in 0.49s ===============================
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

`test_an_unexpected_error_before_the_transaction_frees_the_lock`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
