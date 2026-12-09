---
item: 7.508.00
test: voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_two_re_keys_in_a_row_during_the_delete_leave_nothing_behind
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_two_re_keys_in_a_row_during_the_delete_leave_nothing_behind
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `for attempt in range(MAX_DELETE_PASSES):` became `for attempt in range(1):  # voc-eval3 break`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -396,7 +396,7 @@
     # put its new row before them, which the next read takes. New rows beside the request are refused from the mark
     # on (``put_beside_request``). Past MAX_DELETE_PASSES the delete stops with the request still listed (its rows
     # reachable, new ones refused), and running it again goes on; then the META.
-    for attempt in range(MAX_DELETE_PASSES):
+    for attempt in range(1):  # voc-eval3 break
         rows = _partition_rows(table, request_id, workspace)
         if not rows:
             break
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_two_re_keys_in_a_row_during_the_delete_leave_nothing_behind _______
voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py:229: in test_two_re_keys_in_a_row_during_the_delete_leave_nothing_behind
    assert (moves, _rows(table, WS)) == ([], [])
E   AssertionError: assert (['sup_000000...00:00', ...}]) == ([], [])
E     
E     At index 0 diff: ['sup_00000000rekeyed2'] != []
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_two_re_keys_in_a_row_during_the_delete_leave_nothing_behind
========================= 3 failed, 21 passed in 2.32s =========================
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

Two erasures move the same +1 twice, each between a read of the delete's and its deletes: the delete reads again until nothing but the META is left. Real path: the feature requests' store (shared/feature_requests_store.py, feature_requests_enrich.py, jobs/retention/boards_rekey.py) over moto's table, for the deployment and a workspace; a write's conflict injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
