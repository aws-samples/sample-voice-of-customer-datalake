---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_edits_write_no_raw_copy_and_queue_no_enrichment_the_deployments_do
digest: 9214cef379d9500287cc5bafc10b638472311fedfebb063ad013098ac7c7245c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B2a (voc-mp-g's design, voc-lead.md 21:15 and 00:09): the boards' and requests' routes act in the request's workspace, the engagement API's first routes to.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_edits_write_no_raw_copy_and_queue_no_enrichment_the_deployments_do
```

## Break

In `voc-datalake/lambda/shared/feature_requests_routes.py`, `_stored(scope, updated)` became `archive_request(updated)  # voc-eval break; queue_if_stale(updated)  # voc-eval break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
index 83345ab4b..100f51f8c 100644
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -280,7 +280,8 @@ def put_request(request_id: str):
     if not changes:
         raise ValidationError('Nothing to update: send title, description or fields')
     updated = update_request(scope.table, request_id, changes, workspace=scope.workspace)
-    _stored(scope, updated)
+    archive_request(updated)  # voc-eval break
+    queue_if_stale(updated)  # voc-eval break
     if 'fields' in changes:
         return {'request': _recomputed(scope, request_id, board)}
     return {'request': request_view(updated, _template(board))}
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_workspaces_edits_write_no_raw_copy_and_queue_no_enrichment_the_deployments_do _
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:93: in test_a_workspaces_edits_write_no_raw_copy_and_queue_no_enrichment_the_deployments_do
    assert (archive_request.called, archive_support.called, world.doubles['enrich'].called) == (False, False, False)
E   assert (True, False, True) == (False, False, False)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_workspaces_edits_write_no_raw_copy_and_queue_no_enrichment_the_deployments_do
========================= 1 failed, 13 passed in 2.68s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

The raw copies (the deployment's source profile) and the enrichment's self-invoke (no workspace in its message) are the deployment's only until B2b: a request's edit or a +1's edit in A reaches neither; the same edits without the header (the deployment's rows under A's ids) reach both, as before. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
