---
item: 7.339.00
test: voc-datalake/lambda/api/test/test_operator_routes_workspace.py::TestAWorkspaceNamesItsOwnRadarBrandsOnly::test_an_app_connector_naming_its_workspaces_own_brand_is_saved
digest: 320c0f50ca9a623e44089c324dfbc7afdc1147f79c2b9880b9aaa1d3a11211ba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: e25cf6149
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

Radar's brand claims R3a: in a workspace, a scraper, an app connector or review page, or a CSV/JSON upload may name a Radar brand only from the workspace's own brand list (`check_radar_brand`); any other key, another workspace's, the deployment's or one listed nowhere, is one 400; deployment-wide nothing is read. Also: a workspace job's carried Radar cursor with a null `sk` fails the job.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_operator_routes_workspace.py::TestAWorkspaceNamesItsOwnRadarBrandsOnly::test_an_app_connector_naming_its_workspaces_own_brand_is_saved
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 2's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dcf96b117, train 2 with its landing fixes.

## Break

An app connector's brand is checked under another key than the one it names.

```diff
diff --git a/voc-datalake/lambda/api/integrations_handler.py b/voc-datalake/lambda/api/integrations_handler.py
--- a/voc-datalake/lambda/api/integrations_handler.py
+++ b/voc-datalake/lambda/api/integrations_handler.py
@@ -889,7 +889,7 @@
     _check_app_review_name(source, app_config)
     app_config = _validated_app_config(source, app_config)
     # In a workspace only a brand of its own brand list (its Radar stores the reviews; any other key is dead-lettered).
-    _request.check_radar_brand(app_config.get('radar_brand'))
+    _request.check_radar_brand(f"{app_config.get('radar_brand')}-x")
 
     try:
         secrets, configs_key, configs = _app_configs_in_store(store, source)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_operator_routes_workspace.py:947: in test_an_app_connector_naming_its_workspaces_own_brand_is_saved
E   AssertionError: {'success': False, 'error': "This workspace's Radar has no brand with this key. Add the brand to this workspace's Radar brand list first, or save this without radar_brand."}
E   assert 400 == 200
FAILED voc-datalake/lambda/api/test/test_operator_routes_workspace.py::TestAWorkspaceNamesItsOwnRadarBrandsOnly::test_an_app_connector_naming_its_workspaces_own_brand_is_saved
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `integrations_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

## Reasons

- **Tests the item.** An app connector naming its workspaces own brand is saved.
- **Real path.** The real scrapers, integrations and manual import routes through the workspace layer (`shared/workspace_request.py`), each workspace's brand list in a moto voc-radar, and voc-retention's Radar walk; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers, keys and calls are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (an app connector's brand is checked under another key than the one it names), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/232 on voc-lead's train 2 as 7.339.00 (at dcf96b117, tree 3986cfb2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.339.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
