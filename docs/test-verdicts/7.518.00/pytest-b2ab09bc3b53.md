---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing[erasure-r1]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing[erasure-r1]'
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `return holder_id if is_discard_holder(holder_id, row.get('sk')) and isinstance(holder_id, str) else None` became `return holder_id if isinstance(holder_id, str) else None  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -509,7 +509,7 @@
     """The migration lock's holder a discard's job row names (its request's), or None when it names none of its own
     workspace's."""
     holder_id = row.get(LOCK_HOLDER_FIELD)
-    return holder_id if is_discard_holder(holder_id, row.get('sk')) and isinstance(holder_id, str) else None
+    return holder_id if isinstance(holder_id, str) else None  # voc-eval3 break
 
 
 def is_discard(row: Mapping[str, Any]) -> bool:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheLockOfAPage.test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing[erasure-r1] _
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:128: in test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing
    assert discard_lock.for_job(row, world.aggregates, lambda: True, _now, lambda _s: None) is None
E   AssertionError: assert DiscardLock(table=dynamodb.Table(name='test-aggregates'), holder='erasure-r1', time_left=<function TestTheLockOfAPage....ockOfAPage.test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing.<locals>.<lambda> at 0xe16a059cecf0>) is None
E    +  where DiscardLock(table=dynamodb.Table(name='test-aggregates'), holder='erasure-r1', time_left=<function TestTheLockOfAPage....ockOfAPage.test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing.<locals>.<lambda> at 0xe16a059cecf0>) = <function for_job at 0xe16a09b780f0>({'sk': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'discard': True, 'lock_holder': 'erasure-r1'}, dynamodb.Table(name='test-aggregates'), <function TestTheLockOfAPage.test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing.<locals>.<lambda> at 0xe16a059ceb90>, _now, <function TestTheLockOfAPage.test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing.<locals>.<lambda> at 0xe16a059cecf0>)
E    +    where <function for_job at 0xe16a09b780f0> = discard_lock.for_job
E    +    and   dynamodb.Table(name='test-aggregates') = World(feedback=dynamodb.Table(name='test-feedback'), aggregates=dynamodb.Table(name='test-aggregates'), memory=dynamod...versations'), agents=dynamodb.Table(name='test-agents'), feature_requests=dynamodb.Table(name='test-feature-requests')).aggregates

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing[erasure-r1]
========================= 2 failed, 1 passed in 0.67s ==========================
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

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

`test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing`: as its name says. This case: `erasure-r1`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
