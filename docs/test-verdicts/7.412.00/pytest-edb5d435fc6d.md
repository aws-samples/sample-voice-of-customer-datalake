---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]
digest: fc40792c72aa092a0b4fd02f3f7e83058e93f69cfb72955990197f0f38f361bb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The voc-projects wave's P5, a blocker of the flip: the Documents Library links a workspace's own projects once the projects' switch is on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]'
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `_check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)` became `validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break`. In my scratch tree at train 20's frozen sha (23b785e67) with the two staged landing fixes' files copied in from voc-mp-work's index (the tree above, a3dcd59f); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/library_routes.py b/voc-datalake/lambda/shared/library_routes.py
--- a/voc-datalake/lambda/shared/library_routes.py
+++ b/voc-datalake/lambda/shared/library_routes.py
@@ -386,7 +386,7 @@
     item = store.require_item(_table(), scope, item_id, consistent=True)
     body = json_object_body(app)
     if 'project_id' in body:
-        _check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)
+        validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break
     return {'item': store.public_view(store.update_item(_table(), scope, item, body, _actor(caller)))}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_project_routes_workspace.py:333: in test_an_edit_never_relinks_a_project_that_is_not_its_own
E   AssertionError: (200, {'item': {'item_id': 'lib_20261218120000_c4fc7c69', 'title': 'notes', 'slug': 'notes', 'source': '', ...}})
E   assert 200 == 404
FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_an_edit_never_relinks_a_project_that_is_not_its_own[another-workspaces-project]
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `library_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

## Reasons

The edit's link is decided as the create's: the one 404, and the item as it was. This case: `another-workspaces-project`. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19), for its own evaluator, voc-eval3: train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
