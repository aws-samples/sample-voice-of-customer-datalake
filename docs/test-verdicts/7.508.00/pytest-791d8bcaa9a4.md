---
item: 7.508.00
test: voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_an_edit_of_a_request_that_is_gone_is_a_404_at_the_first_try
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_an_edit_of_a_request_that_is_gone_is_a_404_at_the_first_try
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `except ClientError as error:; if not conflicted(error) or attempt + 1 == CONFLICT_TRIES:` became `except Exception as error:  # voc-eval3 break; if attempt + 1 == CONFLICT_TRIES:`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
index bdafb0527..42d28a392 100644
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -90,8 +90,8 @@ def _retry_conflict[T](write: Callable[[], T], conflicted: Callable[[ClientError
     for attempt in range(CONFLICT_TRIES):
         try:
             return write()
-        except ClientError as error:
-            if not conflicted(error) or attempt + 1 == CONFLICT_TRIES:
+        except Exception as error:  # voc-eval3 break
+            if attempt + 1 == CONFLICT_TRIES:
                 raise
             _pause(attempt)
     raise RuntimeError('unreachable: the last try returns or raises')
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_an_edit_of_a_request_that_is_gone_is_a_404_at_the_first_try _______
voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py:327: in test_an_edit_of_a_request_that_is_gone_is_a_404_at_the_first_try
    assert calls == [1]
E   assert [1, 1, 1] == [1]
E     
E     Left contains 2 more items, first extra item: 1
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py::test_an_edit_of_a_request_that_is_gone_is_a_404_at_the_first_try
========================= 1 failed, 23 passed in 3.62s =========================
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

============================== 1 passed in 0.54s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_request_support_outlives_nothing.py . [100%]

============================== 1 passed in 0.53s ===============================
```

## Reasons

A failed condition is never tried again: one write, the 404. Real path: the feature requests' store (shared/feature_requests_store.py, feature_requests_enrich.py, jobs/retention/boards_rekey.py) over moto's table, for the deployment and a workspace; a write's conflict injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
