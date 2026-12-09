---
item: 7.508.00
test: voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_repeated_plus_one_on_a_request_being_deleted_answers_the_requests_404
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_repeated_plus_one_on_a_request_being_deleted_answers_the_requests_404
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `raise ConflictError(ALREADY_SUPPORTED); if cancelled_by_condition(error, 0):; return ALREADY_THERE` became `return  # voc-eval3 break; if cancelled_by_condition(error, 0):  # voc-eval3 break; return ALREADY_THERE`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
index bdafb0527..1c8e193d1 100644
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -435,7 +435,7 @@ def _put_new_support(table: Any, item: Mapping[str, Any]) -> None:
     """The new +1, beside its request (``put_beside_request``)."""
     answer = put_beside_request(table, item)
     if answer == ALREADY_THERE:
-        raise ConflictError(ALREADY_SUPPORTED)
+        return  # voc-eval3 break
     if answer == REQUEST_GONE:
         raise NotFoundError(REQUEST_NOT_FOUND)
 
@@ -455,10 +455,10 @@ def put_beside_request(table: Any, item: Mapping[str, Any]) -> str:
         ]), _cancelled_by_conflict)
     except ClientError as error:
         # The request first: a row already there beside a request that is gone or going answers the request.
+        if cancelled_by_condition(error, 0):  # voc-eval3 break
+            return ALREADY_THERE
         if cancelled_by_condition(error, 1):
             return REQUEST_GONE
-        if cancelled_by_condition(error, 0):
-            return ALREADY_THERE
         raise
     return WRITTEN
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_repeated_plus_one_on_a_request_being_deleted_answers_the_requests_404 _
voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py:286: in test_a_repeated_plus_one_on_a_request_being_deleted_answers_the_requests_404
    with pytest.raises(NotFoundError, match=requests.REQUEST_NOT_FOUND):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError

FAILED voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_a_repeated_plus_one_on_a_request_being_deleted_answers_the_requests_404
========================= 3 failed, 21 passed in 2.31s =========================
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

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.59s ===============================
```

## Reasons

`test_a_repeated_plus_one_on_a_request_being_deleted_answers_the_requests_404`: as its name says. Real path: the feature requests' store (shared/feature_requests_store.py, feature_requests_enrich.py, jobs/retention/boards_rekey.py) over moto's table, for the deployment and a workspace; a write's conflict injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
