---
item: 7.134.00
test: voc-datalake/lambda/shared/test/test_system_log_sources.py::TestDiscovery::test_each_target_keeps_its_groups_creation_time
digest: 5b2a47bb85960a94a5843b0e9dba730770e3099125280cef159285c4806752e2
verdict: ACCEPT
evaluator: voc-eval/24
author: voc-mp-c/author
sha: 73c55ea39
tree: 78f5a61bc07bd20f710e7e91988eb5ba3bcf5e9e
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
collected 1 item
voc-datalake/lambda/shared/test/test_system_log_sources.py F
voc-datalake/lambda/shared/test/test_system_log_sources.py:99: in test_each_target_keeps_its_groups_creation_time
E   AssertionError: assert {'projects-as...n': None, ...} == {'projects-as...n': None, ...}
FAILED voc-datalake/lambda/shared/test/test_system_log_sources.py::TestDiscovery::test_each_target_keeps_its_groups_creation_time
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `system_log_sources.py` was copied back and compared byte-identical to the staged file:

```
collected 1 item
voc-datalake/lambda/shared/test/test_system_log_sources.py .
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_system_log_sources.py .
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_system_log_sources.py .
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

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
