---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
digest: ce100f90b6d2fb48a3b87c4e400d582ec21c0b50ac45a3ea117b09385d328929
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4's reverse reach (the Mac's 08:51 decision (A), a precondition of the mark): past the mark, an erasure naming the migration's default also reaches the deployment's old keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

An erasure by email is no longer kept on its own walk; past the mark it runs as the deployment's scope and reaches every workspace.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -406,7 +406,7 @@
     carried = run.get(AS_DEPLOYMENT_OF)
     if carried is not None and carried != scope.ws:
         raise ValueError("The run's carried scope names another workspace than its job")
-    if reaches_workspaces(str(run.get('field'))) or workspaces is None:
+    if workspaces is None:  # voc-eval break
         if carried is not None:
             raise ValueError('The run was carried as the deployment for a field that never runs so')
         return False   # an erasure by email keeps its own walk: run as the deployment it would reach every workspace
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:115: in test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
E   AssertionError: assert 'jane' in {'john'}
E    +  where {'john'} = _left({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...}, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 1.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 1.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 1.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Past the mark defaults erasure by email keeps its own walk.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an erasure by email is no longer kept on its own walk; past the mark it runs as the deployment's scope and reaches every workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
