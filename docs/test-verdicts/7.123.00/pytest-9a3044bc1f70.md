---
item: 7.123.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_never_closes_the_deployments_room_vote
digest: 25f0830909b70e5fe7435ef02af9e988b2e117a2fccc116e48dbb0e67f7b6243
verdict: ACCEPT
evaluator: voc-eval/27
author: voc-mp-d/author
sha: 6f8c7adfb
tree: aa58ee1ba56c35196f766033e2ce2af146c68cda
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The prioritization board takes the request's workspace through 7.103.00's seam (3h-S3c part 3): with the seam on, a workspace's rows, ballots and scoring setup live on its own board partition (`WS#{ws}#PRIORITIZATION`), its rows are filtered by the workspace's own roles (only its admin sees every row, never the deployment's `admins` group), only its admin saves its scoring setup, a workspace row's delete never closes the deployment's room vote, and the room votes (still the deployment's) refuse a request naming a workspace before any route. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_never_closes_the_deployments_room_vote
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree e9efc134 on voc-mp-d's 0b0356f7e, `git show :PATH`), on Python 3.15.2. Recorded at 31cd8ce0d
(7.116.00, on origin and an ancestor of the author's HEAD), as voc-lead asked. The author's tree was not edited.

## Break

A row's delete closes its room vote in every scope again.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -3939,7 +3939,7 @@
     # Its open room vote ends with it (best effort, `shared.voting_session_close`). The room votes are the deployment's
     # (api/ballots_handler.py refuses a request naming a workspace, `ROOM_VOTES_STORE`): a workspace's row has none, and its id must
     # never close the deployment's vote of the same id.
-    if _request_scope().workspace is None:
+    if True:
         close_row_sessions(table, [path_row_id])
     # THE ONLY TRACE A COMPLETED DELETE LEAVES. `ballots_deleted` is evidence only in
     # the caller's own response body, and every ballot removed here is a durable
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py F
voc-datalake/lambda/api/test/test_board_routes_workspace.py:264: in test_a_workspace_rows_delete_never_closes_the_deployments_room_vote
E   AssertionError: assert 'closed' == 'open'
FAILED voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_a_workspace_rows_delete_never_closes_the_deployments_room_vote
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .
========================= 1 passed, 1 warning in 0.73s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only A's admin deletes A's row (the editor and the viewer get 403), and the deployment's open room vote under the same row id stays open. Broken, it is closed (line 264).
- **Real path.** The projects API (and the ballots API for the room votes) run end to end through the seam, the
  workspace resolver and the project gate over a moto table (the store edge), each scope with its own board rows; the
  seam's `RESOLVE` is turned on by the fixture (off in the seam-off cases), as the flip will.
- **Not a tautology.** Statuses, texts and keys are literals or rows read back from the table.
- **Stable.** Green 3/3 after the restore (and the whole file, 44 passed, before the breaks); moto, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/27, tree aa58ee1b: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/projects_handler.py) red at line 264, green 3/3 (1.56, 1.02, 1.06 s).
