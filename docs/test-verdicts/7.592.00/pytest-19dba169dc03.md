---
item: 7.592.00
test: voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py::test_without_the_workspaces_table_every_delivery_is_refused_again
digest: 6b62b4372d447bccd102e022e786203e69243bffdcf247361156efa7ba1764f1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: bfc3132ef
tree: 1460a9af2677fe507d28fd2ebccb4ba24ddf7b63
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, (e4)'s webhooks precondition of run --apply (train 59; voc-lead's 23:46 12-13): a webhook without WORKSPACES_TABLE must never serve the deployment's address deployment-wide after the close.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py::test_without_the_workspaces_table_every_delivery_is_refused_again
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 59's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at bfc3132ef.

## Break

The freeze check reads a freeze it cannot read as open: `refusal` returns None where it returned the 503 it fails closed to.

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -448,7 +448,7 @@
     which this answer never refuses (``refuse_after_the_move`` does)."""
     state = _state(reason)
     if isinstance(state, DeploymentMoving):
-        return state
+        return None  # voc-eval break
     return DeploymentMoving() if state.refuses(workspace) else None
 
 
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py F        [100%]
voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py:63: in test_without_the_workspaces_table_every_delivery_is_refused_again
E   assert [500, 500, 500] == [503, 503, 503]
E     
E     At index 0 diff: 500 != 503
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py::test_without_the_workspaces_table_every_delivery_is_refused_again
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py .        [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py .        [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_no_table.py .        [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Without the workspaces table every delivery is refused again.
- **Real path.** The real webhook base (plugins/_shared/base_webhook.py) runs with the deployed freeze cache and its reads (shared/deployment_freeze.py), no WORKSPACES_TABLE; only the queue, the archive and the audit are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the freeze check reads a freeze it cannot read as open: `refusal` returns None where it returned the 503 it fails closed to), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 59 as 7.592.00 (at bfc3132ef, tree 1460a9af), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-d's 14f3ff0d8 (as 7.611.00, a working number), on this same break.
