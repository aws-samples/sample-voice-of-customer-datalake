---
item: 7.378.00
test: voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_build_never_reads_the_freeze
digest: d4ce7cc9e66b244072807eef2a12cd44537d2a328da9bf88914b21bc0cf4672b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

The brief dispatch queues nobody while the migration's freeze is set (3h-M3s-4, "The scheduled jobs" in quiescence): every brief is the deployment's (a workspace's comes with S10), and the release wa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_build_never_reads_the_freeze
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

A build reads the freeze.

```diff
diff --git a/voc-datalake/lambda/briefing/handler.py b/voc-datalake/lambda/briefing/handler.py
--- a/voc-datalake/lambda/briefing/handler.py
+++ b/voc-datalake/lambda/briefing/handler.py
@@ -80,6 +80,7 @@
 
 def consume(event: Mapping[str, Any], now: datetime) -> dict[str, list[dict[str, str]]]:
     """Partial-batch response: the records to retry."""
+    _deployment_frozen()
     resources = tables()
     failures: list[dict[str, str]] = []
     for record in event.get('Records') or []:
```

## Red

```
_____________________ test_a_build_never_reads_the_freeze ______________________
<scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py:125: in test_a_build_never_reads_the_freeze
    read.assert_not_called()
E   AssertionError: Expected 'deployment_frozen' to not have been called. Called 1 times.
E   Calls: [call(dynamodb.Table(name='workspaces')), call().__bool__()].
FAILED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_build_never_reads_the_freeze
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_build_never_reads_the_freeze
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

## Reasons

- **Tests the item.** A build never reads the freeze.
- **Real path.** The real brief worker (`lambda/briefing/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a build reads the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.378.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.378.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.378.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
