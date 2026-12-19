---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py::test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved]
digest: a8a5f7f46f252858c02d014f0db5f93bf709f1fc2801c79a97fcf90d1e3b2371
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py::test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The recall asks only the freeze (write_refused), so after the move it marks the deployment's moved memories used. (Refitted at train 58, on the landing fix's tree 87e705c5, where the code under the old break moved: In memory_handler.py the recall asks only the freeze's refusal, so after the move a recall naming no workspace still marks the deployment's moved memories used.) In the scratch tree:.

```diff
diff --git a/voc-datalake/lambda/api/memory_handler.py b/voc-datalake/lambda/api/memory_handler.py
--- a/voc-datalake/lambda/api/memory_handler.py
+++ b/voc-datalake/lambda/api/memory_handler.py
@@ -687,7 +687,7 @@
     ``default`` slug's guard names (or any workspace while the mark or the guard cannot be read), nor in the
     deployment's memories after the move, their rows having moved into default (or while the mark cannot be read;
     shared/deployment_freeze.py ``read_may_write``), so the recall goes on and writes nothing there."""
-    return deployment_freeze.read_may_write(None if workspace is None else workspace.ws, reason='recall')
+    return deployment_freeze.refusal(None if workspace is None else workspace.ws, reason='recall') is None  # voc-eval2 break
 
 
 def _conflict_statement() -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py F            [100%]
voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py:72: in test_the_routes_recall_asks_with_the_requests_workspace
E   assert True is False
FAILED voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py::test_the_routes_recall_asks_with_the_requests_workspace[deployment-moved]
========================= 1 failed, 1 warning in 1.13s =========================
```

## Green

After `memory_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py .            [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py .            [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_memory_retrieve_freeze.py .            [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

## Reasons

- **tests_item**: After the move (no header) POST /memory/retrieve answers (200, {items: []}) and store.retrieve got touch=False.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
