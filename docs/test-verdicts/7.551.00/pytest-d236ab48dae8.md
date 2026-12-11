---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_route_inventory.py::test_every_write_route_is_classified
digest: 219e51937120804de7801721503c1205ad08d66a2ab119ea88200129724f1f56
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_route_inventory.py::test_every_write_route_is_classified
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the URL analysis route is dropped from the deployment-wide table, so the inventory finds a write route in no class

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -219,7 +219,7 @@
         })),
     'scrapers_handler.py': (
         "the URL analysis is an assist job of the deployment's (its workspace is None)",
-        frozenset({'POST /scrapers/analyze-url'})),
+        frozenset()),  # voc-eval break
     'participants_routes.py': (_SHARED_STORES, frozenset({
         'PUT /participants/settings', 'POST /participants/lists', 'PUT /participants/lists/<list_id>',
         'DELETE /participants/lists/<list_id>', 'POST /participants/lists/<list_id>/members',
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_route_inventory.py F            [100%]
voc-datalake/lambda/api/test/test_freeze_route_inventory.py:308: in test_every_write_route_is_classified
E   AssertionError: Write route(s) the freeze does not classify: scrapers_handler.py POST /scrapers/analyze-url. Add each to shared/deployment_freeze_routes.py (EXEMPT with its kind and reason, or DEPLOYMENT_EVEN_WITH_A_HEADER) or, when the route acts in the workspace its header names, to HONOURS_THE_HEADER here.
E   assert not [('scrapers_handler.py', 'POST /scrapers/analyze-url')]
FAILED voc-datalake/lambda/api/test/test_freeze_route_inventory.py::test_every_write_route_is_classified
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_route_inventory.py .            [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_route_inventory.py .            [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_route_inventory.py .            [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every write route is classified.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the URL analysis route is dropped from the deployment-wide table, so the inventory finds a write route in no class), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.551.00: 7.560.00 (75e92aa4a, the freeze fix and the REJECT rewrites) edited this test's file (test_freeze_route_inventory.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
