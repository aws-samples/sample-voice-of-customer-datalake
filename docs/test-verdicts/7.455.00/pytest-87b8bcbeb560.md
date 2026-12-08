---
item: 7.455.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
```

## Break

In `voc-datalake/lambda/shared/feature_requests_routes.py`, `refuse_filing_in_workspace(scope)` became `refuse_filing_in_workspace(scope)  # voc-eval break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
index 83345ab4b..ec50f1708 100644
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -241,7 +241,6 @@ def post_request():
     body = json_object_body(app)
     board = scope.board(body.get('board'))
     _open(board)
-    refuse_filing_in_workspace(scope)
     text = request_text(body, partial=False, description_required=description_required(board))
     values = field_values(board, 'request', body)
     name = poster_name(body) or viewer.name
@@ -250,6 +249,7 @@ def post_request():
     status = statuses_of(board)[0]['key']
     meta, sup = create_request(scope.table, board, {**text, 'status': status, 'fields': values}, support,
                                (viewer.email, name), workspace=scope.workspace)
+    refuse_filing_in_workspace(scope)  # voc-eval break
     _stored(scope, meta, sup)
     logger.info('Feature request created', extra={'request_id': meta['request_id'], 'board_id': board['board_id'],
                                                    'pool': viewer.pool})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before _
voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py:73: in test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
    assert after['requests'] == before['requests']
E   AssertionError: assert [{'request_id...on': '', ...}] == [{'request_id...on': '', ...}]
E     
E     At index 0 diff: {'request_id': 'fr_4519ec0b842430ff', 'title': 'Dark mode', 'description': 'Please', 'status': 'new', 'fields': {}, 'board_id': 'brd_0000000a', 'reporter_email': 'ada@example.com', 'reporter_name': '', 'created_at': '2026-12-08T12:00:00.869231+00:00', 'updated_at': '2026-12-08T12:00:00.869231+00:00', 'totals': {'supporters': 1}} != {'request_id': 'fr_00000000000000a1', 'board_id': 'brd_0000000a', 'title': 'alderbrook offline mode', 'description': '', 'status': 'new', 'fields': {}, 'reporter_email': 'rhea@example.com', 'reporter_name': 'Rhea', 'totals': ...
E     
E     ...Full output truncated, use '-vv' to show

FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_routes.py::test_a_new_request_or_support_is_refused_in_a_workspace_and_stores_nothing_the_deployments_as_before
========================= 1 failed, 13 passed in 2.54s =========================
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

============================== 1 passed in 0.69s ===============================
```

## Reasons

They hold the person's address and name, which an erasure by email does not reach in a workspace before B4 (tenet D5): refused there once the board or request is found; the deployment's stored and enriched as before. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
