---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit]'
```

## Break

In `voc-datalake/lambda/shared/feature_boards_routes.py`, `scope = _admin_scope()` became `scope = _scope(write=True)  # voc-eval break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_routes.py b/voc-datalake/lambda/shared/feature_boards_routes.py
index 4a45ac956..53100db0e 100644
--- a/voc-datalake/lambda/shared/feature_boards_routes.py
+++ b/voc-datalake/lambda/shared/feature_boards_routes.py
@@ -100,7 +100,7 @@ def get_board_route(board_ref: str):
 def put_board(board_ref: str):
     """Admin: any of name, slug, description, fields, statuses, audience, archived, paused (pausing
     stamps ``paused_at`` / ``paused_by``; resuming clears them)."""
-    scope = _admin_scope()
+    scope = _scope(write=True)  # voc-eval break
     board = scope.board(board_ref)
     changes = with_pause_stamp(board, validate_update(json_object_body(app)), scope.viewer.subject)
     if 'statuses' in changes:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit] _
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:102: in test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group
    assert status == 403
E   assert 200 == 403

FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit]
========================= 1 failed, 13 passed in 2.67s =========================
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

============================== 1 passed in 0.67s ===============================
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

`test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group`: as its name says. This case: `board-edit`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
