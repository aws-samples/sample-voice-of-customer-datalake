---
item: 7.471.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestAStrictSortBound::test_in_a_workspace_the_item_at_the_cursor_is_left_out
digest: dc056876e26163a71447b5a0199ecde3b0ec88934c97110f4c8f9c8859e39f9e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2b: the agents' heartbeat wakes default's agents in default's workspace (on 7.470.00, r2a).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestAStrictSortBound::test_in_a_workspace_the_item_at_the_cursor_is_left_out
```

## Break

In `voc-datalake/lambda/shared/scoped_query.py`, `return f'{_SORT_NAME} > {low}', {_SORT_NAME: self.attribute}, {low: self.low}` became `return f'{_SORT_NAME} >= {low}', {_SORT_NAME: self.attribute}, {low: self.low}  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/scoped_query.py b/voc-datalake/lambda/shared/scoped_query.py
--- a/voc-datalake/lambda/shared/scoped_query.py
+++ b/voc-datalake/lambda/shared/scoped_query.py
@@ -67,7 +67,7 @@
         if self.op == 'begins_with':
             return f'begins_with({_SORT_NAME}, {low})', {_SORT_NAME: self.attribute}, {low: self.low}
         if self.op == 'gt':
-            return f'{_SORT_NAME} > {low}', {_SORT_NAME: self.attribute}, {low: self.low}
+            return f'{_SORT_NAME} >= {low}', {_SORT_NAME: self.attribute}, {low: self.low}  # voc-eval3 break
         if self.op == 'gte':
             return f'{_SORT_NAME} >= {low}', {_SORT_NAME: self.attribute}, {low: self.low}
         return (f'{_SORT_NAME} BETWEEN {low} AND {high}', {_SORT_NAME: self.attribute},
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py F  [100%]
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py:561: in test_in_a_workspace_the_item_at_the_cursor_is_left_out
E   AssertionError: assert ['FEEDBACK#a', 'FEEDBACK#b'] == ['FEEDBACK#b']
E     
E     At index 0 diff: 'FEEDBACK#a' != 'FEEDBACK#b'
E     Left contains one more item: 'FEEDBACK#b'
E     Use -v to get more diff
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestAStrictSortBound::test_in_a_workspace_the_item_at_the_cursor_is_left_out
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `scoped_query.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py .  [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

`test_in_a_workspace_the_item_at_the_cursor_is_left_out`: as its name says. Real path: the agents' heartbeat's own tick (agents/heartbeat/handler.py) over moto's tables, the membership read a stand-in where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.471.00, taken for voc-eval3/1 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval2: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00-fix (at eaeea185b, tree 08b1f94e): train 7.617.00-fix edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00-fix (at eaeea185b, tree 08b1f94e): train 7.617.00-fix edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00-fix (at eaeea185b, tree 08b1f94e): train 7.617.00-fix edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00-fix (at eaeea185b, tree 08b1f94e): train 7.617.00-fix edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
