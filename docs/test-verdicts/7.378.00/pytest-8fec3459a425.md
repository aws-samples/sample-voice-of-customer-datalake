---
item: 7.378.00
test: voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_the_freeze_is_read_from_voc_workspaces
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_the_freeze_is_read_from_voc_workspaces
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

The dispatch reads the freeze from voc-aggregates, not voc-workspaces.

```diff
diff --git a/voc-datalake/lambda/briefing/handler.py b/voc-datalake/lambda/briefing/handler.py
--- a/voc-datalake/lambda/briefing/handler.py
+++ b/voc-datalake/lambda/briefing/handler.py
@@ -123,7 +123,7 @@
     name = os.environ.get('WORKSPACES_TABLE', '')
     if not name:
         raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze cannot be read")
-    return deployment_frozen(_table(name))
+    return deployment_frozen(_table(os.environ.get('AGGREGATES_TABLE', name)))
 
 
 def _is_sqs(event: Mapping[str, Any]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py F              [100%]
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py:86: in test_the_freeze_is_read_from_voc_workspaces
E   AssertionError: assert 'aggregates' == 'workspaces'
E     
E     - workspaces
E     + aggregates
FAILED voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_the_freeze_is_read_from_voc_workspaces
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The freeze is read from voc workspaces.
- **Real path.** The real brief worker (`lambda/briefing/handler.py`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the dispatch reads the freeze from voc-aggregates, not voc-workspaces), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.378.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.378.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
