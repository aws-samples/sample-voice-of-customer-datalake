---
item: 7.339.00
test: voc-datalake/lambda/api/test/test_operator_routes_workspace.py::TestAWorkspaceNamesItsOwnRadarBrandsOnly::test_a_scraper_naming_a_brand_its_workspace_does_not_list_is_refused[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_operator_routes_workspace.py::TestAWorkspaceNamesItsOwnRadarBrandsOnly::test_a_scraper_naming_a_brand_its_workspace_does_not_list_is_refused[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 2's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dcf96b117, train 2 with its landing fixes.

## Break

A key the workspace's own list does not name is refused with the old answer (a workspace takes no Radar brand), not the one that says to add it to the workspace's list.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_request.py b/voc-datalake/lambda/shared/workspace_request.py
--- a/voc-datalake/lambda/shared/workspace_request.py
+++ b/voc-datalake/lambda/shared/workspace_request.py
@@ -239,7 +239,7 @@
             logger.exception('Error reading the workspace Radar brand list')
             raise ServiceError(WORKSPACE_FAULT) from exc
         if not listed:
-            raise ValidationError(RADAR_BRAND_NOT_IN_WORKSPACE)
+            raise ValidationError('A workspace cannot name a Radar brand.')
 
     def require_plugin_enabled(self, plugin_id: str) -> None:
         """In a workspace, 409 ``PLUGIN_NOT_ENABLED`` unless it enabled ``plugin_id`` (a validated plugin id or a
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_operator_routes_workspace.py:909: in test_a_scraper_naming_a_brand_its_workspace_does_not_list_is_refused
voc-datalake/lambda/api/test/test_operator_routes_workspace.py:223: in _refused_unlisted
E   assert (400, 'A work...Radar brand.') == (400, 'This w...radar_brand.')
E     
E     At index 1 diff: 'A workspace cannot name a Radar brand.' != "This workspace's Radar has no brand with this key. Add the brand to this workspace's Radar brand list first, or save this without radar_brand."
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_operator_routes_workspace.py::TestAWorkspaceNamesItsOwnRadarBrandsOnly::test_a_scraper_naming_a_brand_its_workspace_does_not_list_is_refused[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9]
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `workspace_request.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_operator_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 1.07s =========================
```

## Reasons

- **Tests the item.** A scraper naming a brand its workspace does not list is refused.
- **Real path.** The real scrapers, integrations and manual import routes through the workspace layer (`shared/workspace_request.py`), each workspace's brand list in a moto voc-radar, and voc-retention's Radar walk; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers, keys and calls are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a key the workspace's own list does not name is refused with the old answer (a workspace takes no Radar brand), not the one that says to add it to the workspace's list), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/232 on voc-lead's train 2 as 7.339.00 (at dcf96b117, tree 3986cfb2), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.339.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
