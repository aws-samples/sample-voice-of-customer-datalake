---
item: 7.378.00
test: voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_while_frozen_the_tick_queues_nobody
digest: 75f8cf0bff97f7a0afa608daa1bb77568253adcde126c2b4394f8b8d5b76c968
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

The brief dispatch queues nobody while the migration's freeze is set (3h-M3s-4, "The scheduled jobs" in quiescence): every brief is the deployment's (a workspace's comes with S10), and the release wa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_while_frozen_the_tick_queues_nobody
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

The tick queues the subscribers while the freeze is set.

```diff
diff --git a/voc-datalake/lambda/briefing/handler.py b/voc-datalake/lambda/briefing/handler.py
--- a/voc-datalake/lambda/briefing/handler.py
+++ b/voc-datalake/lambda/briefing/handler.py
@@ -107,7 +107,7 @@
     if not queue_url or resources.aggregates is None:
         logger.warning('Brief dispatcher not configured; nothing to do')
         return {'subscribers': 0, 'queued': 0}
-    if _deployment_frozen():
+    if False:
         logger.info("Brief dispatch skipped: the migration's freeze is set")
         metrics.add_metric(name='BriefDispatchDeploymentFrozen', unit='Count', value=1)
         return {'subscribers': 0, 'queued': 0, 'skipped': 'deployment_frozen'}
```

## Red

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py F              [100%]
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py:48: in test_while_frozen_the_tick_queues_nobody
E   AssertionError: assert {'subscribers..., 'queued': 2} == {'subscribers...yment_frozen'}
E     
E     Differing items:
E     {'subscribers': 2} != {'subscribers': 0}
E     {'queued': 2} != {'queued': 0}
E     Right contains 1 more item:
E     {'skipped': 'deployment_frozen'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_while_frozen_the_tick_queues_nobody
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** While frozen the tick queues nobody.
- **Real path.** The real brief worker (`lambda/briefing/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the tick queues the subscribers while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.378.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.378.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
