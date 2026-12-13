---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
digest: cc34c336180fe7bfa141ec0faec4c72e21e5eded6cbb5bc4dedbd7d7aec40577
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The scanner reads the freeze on every run, with or without a deployment session. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; same guard, disabled rather than deleted so the two-line block stays unique (`return sessions, None` appears twice); the docstring above it was rewritten.)

```diff
--- a/voc-datalake/lambda/memory/scanner/handler.py
+++ b/voc-datalake/lambda/memory/scanner/handler.py
@@ -229,2 +229,2 @@
-    if not any(session.get('workspace') is None for session in sessions):
-        return sessions, None
+    if False:  # voc-eval2 break
+        return sessions, None
```

## Red

```
___ test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session ____
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:117: in test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
    read.assert_not_called()
E   AssertionError: Expected 'deployment_frozen' to not have been called. Called 1 times.
E   Calls: [call(dynamodb.Table(name='workspaces'))].
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
============================== 1 failed in 0.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** The freeze is read only when the window holds a deployment session.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the scanner reads the freeze on every run, with or without a deployment session), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.375.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.375.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
