---
item: 7.424.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_every_engineering_row_of_the_workspace_once
digest: b63dddd7df718c9fdd1b3ae095f868e2e26ca153276e9e3b078096f2fd9b8fec
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-l/author
sha: 227b080bbdb46ed9154653cc253ee8b0c3c85336
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_every_engineering_row_of_the_workspace_once
```

## Break

In `voc-datalake/lambda/jobs/workspace_export/engineering.py`, `rows = [Row(_shown(item), {'start': key(item, TABLE_KEY)}) for item in items(page)]` became `rows = [Row(_shown(item), {'start': key(item, TABLE_KEY)}) for item in items(page)] * 2  # voc-eval3 break`. In my scratch tree at train 23's frozen sha (05fd5383d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/engineering.py b/voc-datalake/lambda/jobs/workspace_export/engineering.py
--- a/voc-datalake/lambda/jobs/workspace_export/engineering.py
+++ b/voc-datalake/lambda/jobs/workspace_export/engineering.py
@@ -121,6 +121,6 @@
 def _rows_page(table: WorkspaceTable, cursor: Mapping[str, Any]) -> Page:
     """One Scan page of the workspace's rows (the layer's filter and row check keep them its own)."""
     page = table.scan(Limit=PAGE_LIMIT, ConsistentRead=True, **start(cursor.get('start')))
-    rows = [Row(_shown(item), {'start': key(item, TABLE_KEY)}) for item in items(page)]
+    rows = [Row(_shown(item), {'start': key(item, TABLE_KEY)}) for item in items(page)] * 2  # voc-eval3 break
     following = last_key(page)
     return Page(rows, {'start': following} if following else None)
```

## Red

```
_ TestTheEngineeringScopesExport.test_carries_every_engineering_row_of_the_workspace_once _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py:93: in test_carries_every_engineering_row_of_the_workspace_once
    assert sorted((row['pk'], row['sk']) for row in rows) == sorted(
E   AssertionError: assert [('WS#ws_01JC... 'META'), ...] == [('WS#ws_01JC...000001'), ...]
E     
E     At index 1 diff: ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AMEM#PERSON#sub-ada', 'MEM#m1') != ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#REPO#conn-1', 'KPACK#style')
E     Left contains 7 more items, first extra item: ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RUN#01JD0000000000000000000001', 'MSG#00000001')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_every_engineering_row_of_the_workspace_once
============================== 1 failed in 1.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_every_engineering_row_of_the_workspace_once
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

## Reasons

The scope's workspace export carries each of its engineering rows exactly once. Red on this break at its own assertion (3 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 23 (at 05fd5383d) as 7.424.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 36 (at ec9a1890a) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.424.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.424.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.424.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree fac0c80e at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 04:45 split of 7.614.00's first commit (227b080bb).
