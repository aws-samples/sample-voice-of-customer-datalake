---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_delete_that_is_not_a_discard_holds_nothing
digest: 3f3e266df594e8047baf5a9e496e2ea9a1535dc50bc5f87d10bb81f8f349666e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_delete_that_is_not_a_discard_holds_nothing
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/discard_lock.py`, `if not workspace_deletes.is_discard(row) or holder is None:` became `if holder is None:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
--- a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
@@ -91,7 +91,7 @@
     ``lock_holder``); None for any other delete, and for a discard row that names no holder of its own workspace's
     (the handler fails that job before any sweep: ``NO_HOLDER``)."""
     holder = workspace_deletes.discard_lock_holder(row)
-    if not workspace_deletes.is_discard(row) or holder is None:
+    if holder is None:  # voc-eval3 break
         return None
     return DiscardLock(table=table, holder=holder, time_left=time_left, now=now, sleep=sleep)
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ TestTheLockOfAPage.test_a_delete_that_is_not_a_discard_holds_nothing _____
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:122: in test_a_delete_that_is_not_a_discard_holds_nothing
    assert discard_lock.for_job({**_ROW, workspace_deletes.DISCARD_FIELD: 'yes'}, world.aggregates,
E   AssertionError: assert DiscardLock(table=dynamodb.Table(name='test-aggregates'), holder='migration-discard-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#c0ff...ep=<function TestTheLockOfAPage.test_a_delete_that_is_not_a_discard_holds_nothing.<locals>.<lambda> at 0xfef93ce73320>) is None
E    +  where DiscardLock(table=dynamodb.Table(name='test-aggregates'), holder='migration-discard-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#c0ff...ep=<function TestTheLockOfAPage.test_a_delete_that_is_not_a_discard_holds_nothing.<locals>.<lambda> at 0xfef93ce73320>) = <function for_job at 0xfef9466e3d70>({'sk': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'discard': 'yes', 'lock_holder': 'migration-discard-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#c0ffee'}, dynamodb.Table(name='test-aggregates'), <function TestTheLockOfAPage.test_a_delete_that_is_not_a_discard_holds_nothing.<locals>.<lambda> at 0xfef9425d7060>, _now, <function TestTheLockOfAPage.test_a_delete_that_is_not_a_discard_holds_nothing.<locals>.<lambda> at 0xfef93ce73320>)
E    +    where <function for_job at 0xfef9466e3d70> = discard_lock.for_job
E    +    and   dynamodb.Table(name='test-aggregates') = World(feedback=dynamodb.Table(name='test-feedback'), aggregates=dynamodb.Table(name='test-aggregates'), memory=dynamod...versations'), agents=dynamodb.Table(name='test-agents'), feature_requests=dynamodb.Table(name='test-feature-requests')).aggregates

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_delete_that_is_not_a_discard_holds_nothing
========================= 1 failed, 16 passed in 9.89s =========================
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

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

`test_a_delete_that_is_not_a_discard_holds_nothing`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
