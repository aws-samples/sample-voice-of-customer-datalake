---
item: 7.412.00
test: voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_a_member_who_cannot_see_the_project_does_not_link_it[an-editor-off-the-project]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_a_member_who_cannot_see_the_project_does_not_link_it[an-editor-off-the-project]'
```

## Break

In `voc-datalake/lambda/shared/library_routes.py`, `_check_project(validated_text(body.get('project_id'), 'project_id', 128), context, caller)` became `validated_text(body.get('project_id'), 'project_id', 128)  # voc-eval3 break`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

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
voc-datalake/lambda/api/test/test_project_routes_workspace.py:348: in test_a_member_who_cannot_see_the_project_does_not_link_it
E   AssertionError: assert (200, {'item'...e': '', ...}}) == (404, {'succe...t not found'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_routes_workspace.py::test_a_member_who_cannot_see_the_project_does_not_link_it[an-editor-off-the-project]
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `library_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

## Reasons

Fay edits A's library but is on none of A's projects, and A's project is private: the one 404, as for a project that is not there, on a create and an edit; the deployment's ``admins`` group grants nothing in A. This case: `an-editor-off-the-project`. Real path: the Documents Library's routes through the API's handler (shared/library_routes.py) over moto's tables, the projects' switch on or off as each case sets it; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.412.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.412.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
