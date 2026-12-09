---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
digest: ee44d54985d122b432ea800b5c7f79355ecd9a1dfa26bcf704c096e597b07984
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The workspace delete's belt beside M3-2's refusal (voc-mp-d agreed): a delete moves the listing row only from active, and its cancel back to active only from deleting, so a marked default's listing r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `raise ConflictError(LISTING_NOT_ACTIVE) from error   # META active, the listing row migrating (7.497.00)` became `pass  # voc-eval3 break; META active, the listing row migrating (7.497.00)`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -455,7 +455,7 @@
     if isinstance(error, ClientError) and error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
         if (cancelled_by_condition(error, 1) and not cancelled_by_condition(error, 0)
                 and _listing_migrating(workspaces, row, ws)):
-            raise ConflictError(LISTING_NOT_ACTIVE) from error   # META active, the listing row migrating (7.497.00)
+            pass  # voc-eval3 break; META active, the listing row migrating (7.497.00)
         raise ConflictError(CHANGED_MEANWHILE) from error
     raise error
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing _
voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:54: in test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
    assert (status, body['error']) == (409, LISTING_NOT_ACTIVE)   # named: no "reload and try again"
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert (409, 'The wo...nd try again') == (409, 'This w...it to writes')
E     
E     At index 1 diff: 'The workspace changed while the delete was being requested. Reload and try again' != "This workspace is still being set up by the deployment's move into workspaces: it can be deleted once that move opens it to writes"
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing
========================= 1 failed, 6 passed in 6.35s ==========================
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

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 1.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 1.68s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 1.69s ===============================
```

## Reasons

`test_a_delete_of_a_workspace_whose_listing_row_is_not_active_is_refused_and_writes_nothing`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
