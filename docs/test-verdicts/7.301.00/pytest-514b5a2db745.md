---
item: 7.301.00
test: voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_bs_row_under_as_header_is_refused_as_a_row_that_exists_nowhere[POST]
digest: 99e5f4e64572d8e0cec48d8d57ed71195a77a113d0f85da7d4ff442abd01dd49
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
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

The room votes per workspace (area 5, V1), behind the projects seam.
- A room vote scores one board: the deployment's (`PRIORITIZATION`) or a workspace's own (`WS#{ws}#PRIORITIZATION`).
  Its session, the row's pointer and its ballots are rows of that board's scope, and its scoring setup is that
  board's.
- The facilitator routes (open, find, status, close) take their workspace from the projects seam and are gated on the
  row's project there.
- The public routes (a phone's config and submit) never read a header. A vote opened in a workspace writes a routing
  row, `VOTE#{id}` / `META`, before the session, expiring with it, and the phone's id finds its workspace only
  through it. A route to a workspace that is not active answers as an unknown session.
- A row's or a project's delete closes its own board's votes only.
- With the seam off (`RESOLVE` off, as in production until the flip) every facilitator request is the deployment's,
  whatever the header, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_bs_row_under_as_header_is_refused_as_a_row_that_exists_nowhere[POST]'
```

Every run below is this command, run from the root of a scratch tree checked out at d1d9b550a (the carry's base) whose
files were made equal to the carry's staged tree 50439859 (V1, first judged on 8d7e16989
with its own staged tree 4a37efaa), file by file from its index. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was
added to show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Opening a vote looks the row up on any board when the request's has none, and the project gate is skipped.

```diff
diff --git a/voc-datalake/lambda/api/ballots_handler.py b/voc-datalake/lambda/api/ballots_handler.py
--- a/voc-datalake/lambda/api/ballots_handler.py
+++ b/voc-datalake/lambda/api/ballots_handler.py
@@ -927,14 +927,14 @@
     workspace = scope.workspace
     body = json_object_body(app)
     row_id = validated_row_id(body.get('row_id'))
-    row = _existing_row(row_id, workspace=workspace)
+    row = _existing_row(row_id, workspace=workspace) or next(iter(_table().scan(FilterExpression=__import__('boto3.dynamodb.conditions', fromlist=['Attr']).Attr('sk').eq(f'ROW#{row_id}'))['Items']), None)
     if row is None:
         # 404 about the world, not 400 about the request: the id is well-formed
         # and the page sent one it was shown — a row created moments ago in
         # another tab, or a stale tab after this deployment re-keyed rows. The
         # id is not echoed (unbounded caller input, the module's standing rule).
         raise NotFoundError(_MISSING_ROW_MESSAGE)
-    _require_row_project_edit(row, scope=scope)
+    pass  # (the gate skipped)
     now = _now()
     existing = _open_session_for_row(row_id, now, workspace)
     if existing is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_ballots_routes_workspace.py:174: in test_bs_row_under_as_header_is_refused_as_a_row_that_exists_nowhere
E   AssertionError: assert (200, {'succe...'open', ...}}) == (404, {'succe...en the vote'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_ballots_routes_workspace.py::test_bs_row_under_as_header_is_refused_as_a_row_that_exists_nowhere[POST]
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `ballots_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_ballots_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

## Reasons

- **tests_item**: opening a vote on B's row under A's header, as A's admin, answers exactly what a row that exists nowhere does, a 404, and writes nothing.
- **real_path**: the ballots API's own routes run through its Powertools app (`workspace_route_call`) over moto's voc-aggregates, projects and workspaces tables (test_project_routes_workspace.py's world: workspaces A and B, a project in each and one of the deployment's), with the handler's own seam, project gate, routing row (`shared/workspace_routing.py`) and session keys (`shared/voting_session_close.py`). The seam's `RESOLVE` is set on by the test, as the flip will set it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red). Two walls hold here, each alone: the row's read on the request's board, and the row's project gate in that workspace. A row found on another board is still refused by the gate, B's project not being A's; the break above breaks both.
- **not_tautology**: the expected statuses, keys, boards and counts are the test's literals (each board's row names
  its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.301.00, for its own evaluator (voc-eval3), at our split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.301.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.301.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
