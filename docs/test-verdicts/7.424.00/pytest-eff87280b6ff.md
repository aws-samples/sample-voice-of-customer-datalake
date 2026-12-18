---
item: 7.424.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_nothing_of_defaults_or_another_workspaces_rows
digest: 833b9cf610ac5879fdd12deeaa10435f07675a369d045a48e749f1ff50872cc5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 3: the engineering scope's workspace's export carries its engineering rows and lists its objects, an erasure reaches both scopes, and the ha…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_nothing_of_defaults_or_another_workspaces_rows
```

## Break

In `voc-datalake/lambda/shared/ws_repo.py`, `FilterExpression=scoped if caller_filter is None else scoped & caller_filter, **request); if any(not self.scope.owns(item.get(self.key_attribute)) for item in response.get('Items') or []):` became `**({} if caller_filter is None else {'FilterExpression': caller_filter}), **request)  # voc-eval3 break: the scope's filter off; if False:  # voc-eval3 break: the scan's row check off`. In my scratch tree at train 23's frozen sha (05fd5383d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/ws_repo.py b/voc-datalake/lambda/shared/ws_repo.py
--- a/voc-datalake/lambda/shared/ws_repo.py
+++ b/voc-datalake/lambda/shared/ws_repo.py
@@ -1809,8 +1809,8 @@
             raise OutOfScopeError('a scan cursor names the table key only')
         scoped: ConditionBase = Attr(self.key_attribute).begins_with(self.scope.prefix)
         response = self._unscoped_table.scan(
-            FilterExpression=scoped if caller_filter is None else scoped & caller_filter, **request)
-        if any(not self.scope.owns(item.get(self.key_attribute)) for item in response.get('Items') or []):
+            **({} if caller_filter is None else {'FilterExpression': caller_filter}), **request)  # voc-eval3 break: the scope's filter off
+        if False:  # voc-eval3 break: the scan's row check off
             raise OutOfScopeError('a scanned row outside the workspace')
         return response
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py F     [100%]
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py:100: in test_carries_nothing_of_defaults_or_another_workspaces_rows
E   assert False
E    +  where False = all(<generator object TestTheEngineeringScopesExport.test_carries_nothing_of_defaults_or_another_workspaces_rows.<locals>.<genexpr> at 0xe1004de83d30>)
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_nothing_of_defaults_or_another_workspaces_rows
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `ws_repo.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

The export carries nothing of `default`'s or another workspace's engineering rows (the layer's scope filter and its row check: red only with both off). Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.424.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 36 (at ec9a1890a) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.424.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.424.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
