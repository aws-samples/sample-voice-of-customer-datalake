---
item: 7.508.00
test: voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_request_with_more_plus_ones_than_one_read_holds_is_deleted_whole
digest: b4e61b1f8786a42990e9d3d820981be6dd87b4b7e3341384d0dfdc3e9f0dca52
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B4c (on 7.506.00; its review's first-principles finding): a +1 never outlives its request.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_request_with_more_plus_ones_than_one_read_holds_is_deleted_whole
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `for attempt in range(MAX_DELETE_PASSES):; return [row for row in rows if row.get('sk') != 'META']` became `for attempt in range(1):  # voc-eval3 break; return [row for row in rows if row.get('sk') != 'META'][:MAX_SUPPORTS]  # voc-eval3 break`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
index bdafb0527..90031bbcf 100644
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -396,7 +396,7 @@ def delete_request(table: Any, request: Mapping[str, Any], *, workspace: Workspa
     # put its new row before them, which the next read takes. New rows beside the request are refused from the mark
     # on (``put_beside_request``). Past MAX_DELETE_PASSES the delete stops with the request still listed (its rows
     # reachable, new ones refused), and running it again goes on; then the META.
-    for attempt in range(MAX_DELETE_PASSES):
+    for attempt in range(1):  # voc-eval3 break
         rows = _partition_rows(table, request_id, workspace)
         if not rows:
             break
@@ -470,7 +470,7 @@ def _partition_rows(table: Any, request_id: str, workspace: WorkspaceScope | Non
                              'ExpressionAttributeValues': {':pk': request_pk(request_id, workspace=workspace)},
                              'ProjectionExpression': '#pk, #sk', 'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'},
                              'ConsistentRead': True})
-    return [row for row in rows if row.get('sk') != 'META']
+    return [row for row in rows if row.get('sk') != 'META'][:MAX_SUPPORTS]  # voc-eval3 break
 
 
 def _delete_rows(table: Any, rows: Sequence[Mapping[str, Any]]) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_a_request_with_more_plus_ones_than_one_read_holds_is_deleted_whole ____
voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py:126: in test_a_request_with_more_plus_ones_than_one_read_holds_is_deleted_whole
    assert _rows(table, WS) == []
E   AssertionError: assert [{'pk': 'WS#w...0000f1', ...}] == []
E     
E     Left contains one more item: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FR#fr_00000000000000f1', 'sk': 'SUP#sup_c03559b7e5eb4a16', 'support_id': 'sup_c03559b7e5eb4a16', 'request_id': 'fr_00000000000000f1', ...}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_request_with_more_plus_ones_than_one_read_holds_is_deleted_whole
========================= 4 failed, 20 passed in 2.28s =========================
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

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.60s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.60s ===============================
```

## Reasons

`test_a_request_with_more_plus_ones_than_one_read_holds_is_deleted_whole`: as its name says. Real path: the feature requests' store (shared/feature_requests_store.py, feature_requests_enrich.py, jobs/retention/boards_rekey.py) over moto's table, for the deployment and a workspace; a write's conflict injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
