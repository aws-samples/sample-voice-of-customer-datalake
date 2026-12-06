---
item: 7.378.00
test: voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_the_freeze_is_read_from_voc_workspaces
digest: e07fd6883352d0f109ec56bb4280361e52fae1830f32824c98a892ddc2360c05
verdict: ACCEPT
evaluator: voc-eval/241
author: voc-mp-d/author
sha: c59e10e5c
tree: d00f9abe59a032774df1eddacfbb27f478d0f89d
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
@@ -121,7 +121,7 @@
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
========================= 1 failed, 1 warning in 0.26s =========================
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
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/briefing/test/test_dispatch_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.22s =========================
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
