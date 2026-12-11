---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
digest: 43033bdcb2810f3cc2fa9c6b410ef65cb47dc716ae5e7f59d27f87296fd9eb09
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
```

## Break

A new feature request in a workspace is stored before it is refused, not refused before anything is stored.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -238,7 +238,6 @@
     body = json_object_body(app)
     board = scope.board(body.get('board'))
     _open(board)
-    refuse_filing_in_workspace(scope)
     text = request_text(body, partial=False, description_required=description_required(board))
     values = field_values(board, 'request', body)
     name = poster_name(body) or viewer.name
@@ -247,6 +246,7 @@
     status = statuses_of(board)[0]['key']
     meta, sup = create_request(scope.table, board, {**text, 'status': status, 'fields': values}, support,
                                (viewer.email, name), workspace=scope.workspace)
+    refuse_filing_in_workspace(scope)  # voc-eval break
     _stored(scope, meta, sup)
     logger.info('Feature request created', extra={'request_id': meta['request_id'], 'board_id': board['board_id'],
                                                    'pool': viewer.pool})
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py F   [100%]
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:77: in test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
E   AssertionError: assert [{'request_id...on': '', ...}] == [{'request_id...on': '', ...}]
E     
E     At index 0 diff: {'request_id': 'fr_77f7b307ffbc42f1', 'title': 'Dark mode', 'description': 'Please', 'status': 'new', 'fields': {}, 'board_id': 'brd_0000000a', 'reporter_email': 'ada@example.com', 'reporter_name': '', 'created_at': '2026-12-11T12:00:00.695141+00:00', 'updated_at': '2026-12-11T12:00:00.695141+00:00', 'totals': {'supporters': 1}} != {'request_id': 'fr_00000000000000a1', 'boar
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `feature_requests_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py .   [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

They hold the person's address and name, which an erasure by email does not reach in a workspace before B4 (tenet D5): refused there once the board or request is found; the deployment's stored and enriched as before. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.455.00, for its own evaluator, voc-eval3, a pick of the carry's seeded audit: the support-change record carried this entry, and its earlier verdict's Break no longer places on the code as it is now (2 hunks); the same rule broken at its current place is red at the test's own assertion. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
