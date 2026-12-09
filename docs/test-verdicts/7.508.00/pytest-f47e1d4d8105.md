---
item: 7.508.00
test: voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_delete_whose_rows_keep_changing_stops_at_its_cap_with_the_request_still_listed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_delete_whose_rows_keep_changing_stops_at_its_cap_with_the_request_still_listed
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `if attempt + 1 == MAX_DELETE_PASSES:; raise RuntimeError("the request's rows kept changing while it was deleted: run the delete again")` became `pass  # voc-eval3 break`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -400,8 +400,7 @@
         rows = _partition_rows(table, request_id, workspace)
         if not rows:
             break
-        if attempt + 1 == MAX_DELETE_PASSES:
-            raise RuntimeError("the request's rows kept changing while it was deleted: run the delete again")
+        pass  # voc-eval3 break
         _delete_rows(table, rows)
     write_meta(lambda: table.delete_item(Key=request_key(request_id, workspace=workspace)))
     conditional_write(table.update_item, Key=board_key(board_id_of(request), workspace=workspace),
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_delete_whose_rows_keep_changing_stops_at_its_cap_with_the_request_still_listed _
voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py:304: in test_a_delete_whose_rows_keep_changing_stops_at_its_cap_with_the_request_still_listed
    pytest.raises(RuntimeError):
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE RuntimeError

FAILED voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_delete_whose_rows_keep_changing_stops_at_its_cap_with_the_request_still_listed
========================= 1 failed, 23 passed in 2.30s =========================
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

============================== 1 passed in 0.61s ===============================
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

Each pass's deletes meet a re-key that moved the +1 again: at the cap the delete stops before the META, the request still listed (its row reachable, new +1s refused), and a delete run again finishes. Real path: the feature requests' store (shared/feature_requests_store.py, feature_requests_enrich.py, jobs/retention/boards_rekey.py) over moto's table, for the deployment and a workspace; a write's conflict injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
