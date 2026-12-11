---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_counters_that_refuse_stop_before_the_last_check
digest: d2f6ba1fcb2209de7259a60a44e748aa18b40327452865d9cf5fe1782712f00f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

3h-M3's cut-over, M3-5: the opening (7.525.00), and the three fixes its carries named: its steps in
order (the routes, the counters, the last check, open writes, then the close handed the check's answer), every page
renewing the run's hold, each stop named with its step, an injected step's own reason kept in the run's report and
record, an owner who left default leaving their agents off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_counters_that_refuse_stop_before_the_last_check
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The last check runs before the counters. (voc-eval2's own break: none of voc-eval3's turned this test red at its own assertion.) (Refitted at train 39, 529f652d: 7.533.00's hold moved the opening's steps one block out, so each line of the break is 4 spaces less indented; the same lines otherwise.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -178,6 +178,6 @@
-    counted = steps.counters(held, default)
-    if counted.get('status') != cutover.m1.READY:
-        return _injected_stop(counted, COUNTERS_REFUSED, STEP_COUNTERS)
-    checked = steps.last_check(held, holder)
-    if checked.get('status') != cutover.m1.READY:   # before open_writes drops the saved links (7.505.00's carry)
-        return _injected_stop(checked, LAST_CHECK_REFUSED, STEP_LAST_CHECK)
+    checked = steps.last_check(held, holder)
+    if checked.get('status') != cutover.m1.READY:   # before open_writes drops the saved links (7.505.00's carry)
+        return _injected_stop(checked, LAST_CHECK_REFUSED, STEP_LAST_CHECK)
+    counted = steps.counters(held, default)
+    if counted.get('status') != cutover.m1.READY:
+        return _injected_stop(counted, COUNTERS_REFUSED, STEP_COUNTERS)
```

## Red

```
_____________ test_counters_that_refuse_stop_before_the_last_check _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:241: in test_counters_that_refuse_stop_before_the_last_check
    assert f'last-check:{HOLDER}' not in _steps_run(steps)
E   AssertionError: assert 'last-check:migration-m3-run777' not in ['listing-name', 'tokens', 'voice-sessions', 'deleted-projects', 'forms', 'plugins', ...]
E    +  where ['listing-name', 'tokens', 'voice-sessions', 'deleted-projects', 'forms', 'plugins', ...] = _steps_run(<shared.test.test_migrate_opening.Steps object at 0xf2b9f70e9a90>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_counters_that_refuse_stop_before_the_last_check
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_counters_that_refuse_stop_before_the_last_check
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

## Reasons

- **tests_item**: counters that refuse stop the opening `counters_refused` at the counters, their own reason kept, before the last check.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
