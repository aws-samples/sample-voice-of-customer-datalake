---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit]
digest: 19a7de4ae7402b91c4e827fe627a87747794fa9e7b583cd39bacaf040d4efc91
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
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
@@ -100,7 +100,7 @@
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

```
_ test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit] _
<scratch>/voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:142: in test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group
    assert status == 403
E   assert 200 == 403
FAILED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit]
============================== 1 failed in 1.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group[board-edit]
============================== 1 passed in 2.30s ===============================
```

```
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 1.94s ===============================
```

## Reasons

`test_every_admin_write_in_a_workspace_takes_its_admin_never_the_deployments_group`: as its name says. This case: `board-edit`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.455.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
