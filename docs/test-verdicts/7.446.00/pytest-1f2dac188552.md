---
item: 7.446.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_each_key_of_a_workspace_is_under_its_own_prefix
digest: ee7cc8df71de8d249b89aa798bc587ac74e6649b0cf28fc3051e388bf3ea0af4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

3h, the feedback boards' workspace form, B1 of 5 (voc-mp-g's design, voc-lead.md 21:15): the boards' store takes a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_each_key_of_a_workspace_is_under_its_own_prefix
```

## Break

In `voc-datalake/lambda/shared/feature_requests_store.py`, `return {'pk': request_pk(request_id, workspace=workspace), 'sk': f'SUP#{support_id}'}` became `return {'pk': request_pk(request_id, workspace=None), 'sk': f'SUP#{support_id}'}  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_store.py b/voc-datalake/lambda/shared/feature_requests_store.py
index 1fd7d2e55..23adcfd60 100644
--- a/voc-datalake/lambda/shared/feature_requests_store.py
+++ b/voc-datalake/lambda/shared/feature_requests_store.py
@@ -74,7 +74,7 @@ def request_key(request_id: str, *, workspace: WorkspaceScope | None = None) ->
 
 
 def support_key(request_id: str, support_id: str, *, workspace: WorkspaceScope | None = None) -> dict[str, str]:
-    return {'pk': request_pk(request_id, workspace=workspace), 'sk': f'SUP#{support_id}'}
+    return {'pk': request_pk(request_id, workspace=None), 'sk': f'SUP#{support_id}'}  # voc-eval3 break
 
 
 def supporters_of(request: Mapping[str, Any]) -> int:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_each_key_of_a_workspace_is_under_its_own_prefix _____________
voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py:72: in test_each_key_of_a_workspace_is_under_its_own_prefix
    assert all(str(key['pk']).startswith(prefix) for key in keys)
E   assert False
E    +  where False = all(<generator object test_each_key_of_a_workspace_is_under_its_own_prefix.<locals>.<genexpr> at 0xf0ac2e81b790>)
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_each_key_of_a_workspace_is_under_its_own_prefix
============================== 1 failed in 0.47s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

`test_each_key_of_a_workspace_is_under_its_own_prefix`: as its name says. Real path: the boards' stores (shared/feature_boards_store.py, feature_requests_store.py, feature_boards_limits.py) over moto's table and its listing index; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
