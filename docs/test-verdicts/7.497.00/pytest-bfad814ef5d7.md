---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `if (cancelled_by_condition(error, 2) and not cancelled_by_condition(error, 0); and not cancelled_by_condition(error, 1)):` became `if cancelled_by_condition(error, 2):  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -648,8 +648,7 @@
         if now_row.get('status') == CANCELLED:
             return job_view(now_row, now)
         # DynamoDB reports every entry whose condition failed, so the job row and META both passed here.
-        if (cancelled_by_condition(error, 2) and not cancelled_by_condition(error, 0)
-                and not cancelled_by_condition(error, 1)):
+        if cancelled_by_condition(error, 2):  # voc-eval3 break
             # only the listing row refused (7.497.00): the delete goes on, so say it where an operator looks (D5)
             logger.warning('Workspace delete cancel refused: its listing row is out of step; the delete still runs',
                            extra={'workspace_id': scope.ws, 'fence_at': str(now_row.get('fence_at'))})
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads _
voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:117: in test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
    assert (status, body['error']) == (409, TOO_LATE_TO_CANCEL)
E   assert (409, 'The de...cancel again') == (409, 'The de...be cancelled')
E     
E     At index 1 diff: "The delete was not cancelled: the workspace's listing row no longer reads deleting, and the delete still runs when its waiting period ends. Ask an operator to find why the row moved before then (one reading migrating is the deployment's move and must not be set back), then cancel again" != 'The delete has begun deleting: it can no longer be cancelled'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_of_a_delete_that_began_is_too_late_whatever_its_listing_row_reads
========================= 1 failed, 6 passed in 5.35s ==========================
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

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 0.62s ===============================
```

## Reasons

The job row refuses too (the job began): too late to cancel, never the listing row's message. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
