---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing[erasure-r1]
digest: 06d73fe5302a541672b1eded17d9f20ed7662710b6ca6ca77826c481cc883360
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing[erasure-r1]'
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `return holder_id if is_discard_holder(holder_id, row.get('sk')) and isinstance(holder_id, str) else None` became `return holder_id if isinstance(holder_id, str) else None  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -516,7 +516,7 @@
     """The migration lock's holder a discard's job row names (its request's), or None when it names none of its own
     workspace's."""
     holder_id = row.get(LOCK_HOLDER_FIELD)
-    return holder_id if is_discard_holder(holder_id, row.get('sk')) and isinstance(holder_id, str) else None
+    return holder_id if isinstance(holder_id, str) else None  # voc-eval3 break
 
 
 def is_discard(row: Mapping[str, Any]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py F         [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:133: in test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing
E   AssertionError: assert DiscardLock(table=dynamodb.Table(name='test-aggregates'), holder='erasure-r1', time_left=<function TestTheLockOfAPage....ockOfAPage.test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing.<locals>.<lambda> at 0xe10677be8e00>) is None
E    +  where DiscardLock(table=dynamodb.Table(name='test-aggregates'), holder='erasure-r1', time_left=<function TestTheLockOfAPage....ockOfAPage.test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing.<locals>.<lambda> at 0xe10677be8e00>) = <function for_job at 0xe1067b3d0300>({'sk': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'discard': True, 'lock_holder': 'erasure-r1'}, dynamodb.Table(name
E    +    where <function for_job at 0xe1067b3d0300> = discard_lock.for_job
E    +    and   dynamodb.Table(name='test-aggregates') = World(feedback=dynamodb.Table(name='test-feedback'), aggregates=dynamodb.Table(name='test-aggregates'), memory=dynamod...versations'), agents=dynamodb.Table(name='test-agents'), feature_requests=dynamodb.Table(name='test-feature-requests')).aggregates
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing[erasure-r1]
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `workspace_deletes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

## Reasons

`test_a_discard_row_naming_no_holder_of_its_own_workspace_holds_nothing`: as its name says. This case: `erasure-r1`. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
