---
item: 7.134.00
test: voc-datalake/lambda/shared/test/test_system_log_sources.py::TestDiscovery::test_each_target_keeps_its_groups_creation_time
digest: a34ab382c674bd7431f7a6d5ecbfa5e2a30be52aeb183d5cc760e8e8aa8e60cc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix: the daily cost rollup no longer fails a day because a log group was created after that day. Insights refuses a
query whose end is before a named group's creation, and the rollup named every Lambda group, so the day before a new
Lambda's first log line was never written. The discovery now keeps each group's creation time (DescribeLogGroups'
`creationTime`), and each day's query leaves out the groups created after its end.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_system_log_sources.py::TestDiscovery::test_each_target_keeps_its_groups_creation_time
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the
author's staged tree fba09917 (its working tree equals its index; the change against 73c55ea39 is the fix alone),
on Python 3.15.2. Recorded at 73c55ea39 as the author asked. The author's tree was not edited.

## Break

The discovery drops each group's `creationTime` (every target's creation time unknown), as before this fix.

```diff
diff --git a/voc-datalake/lambda/shared/system_log_sources.py b/voc-datalake/lambda/shared/system_log_sources.py
--- a/voc-datalake/lambda/shared/system_log_sources.py
+++ b/voc-datalake/lambda/shared/system_log_sources.py
@@ -147,7 +147,7 @@
         for group in page.get('logGroups', []):
             name = group.get('logGroupName', '')
             if isinstance(name, str) and name:
-                created = group.get('creationTime')
+                created = None
                 # (a bool is an int to Python: never a creation time)
                 groups.append((name, created if isinstance(created, int) and not isinstance(created, bool) else None))
     return groups
```

## Red

```
E   AssertionError: assert {'projects-as...n': None, ...} == {'projects-as...n': None, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'projects-assist': None} != {'projects-assist': 1763000000000}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_system_log_sources.py::TestDiscovery::test_each_target_keeps_its_groups_creation_time
============================== 1 failed in 0.62s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_system_log_sources.py::TestDiscovery::test_each_target_keeps_its_groups_creation_time
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **Tests the item.** The listing gives one group an integer `creationTime` and two others a bool and a string. The
  test asserts each discovered target's creation time: the integer kept, anything that is not an integer read as
  unknown (None), never as a time. That is the input the fixed day query needs.
- **Real path.** `shared/system_log_sources.py` `discover` runs over a fake DescribeLogGroups paginator (the AWS edge).
- **Not a tautology.** The expected map is a literal.
- **Fails on the break.** With `creationTime` dropped the integer group's time is None: line 99.
- **Stable.** Green 3/3 (and its file and the cost rollup's, 83 passed, before the break); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Judged again on tree 7f1fd725 (on b702d5c02): the same break red at line 99, and green 3/3 (0.31/0.31/0.31 s).
- **Renumbered.** The item was renumbered 7.129.00 to 7.132.00 (tree 78f5a61b): this test's digest and every product file of the break are byte-identical to the tree judged (7f1fd725).
- **Re-recorded.** Recorded under 7.132.00 by voc-eval/24.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.134.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
