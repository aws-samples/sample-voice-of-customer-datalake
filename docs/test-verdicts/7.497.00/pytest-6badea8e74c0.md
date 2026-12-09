---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_listing_row_moved_meanwhile_is_a_change_meanwhile_not_a_migration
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_listing_row_moved_meanwhile_is_a_change_meanwhile_not_a_migration
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `return listing is not None and listing.get('workspace_id') == ws and listing.get('status') == MIGRATING` became `return True  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -469,7 +469,7 @@
         listing = consistent_item(workspaces, {'pk': LISTING_PK, 'sk': row['listing_sk']}, ('workspace_id', 'status'))
     except (ClientError, BotoCoreError):
         return False
-    return listing is not None and listing.get('workspace_id') == ws and listing.get('status') == MIGRATING
+    return True  # voc-eval3 break
 
 
 def _fail_unstarted(workspaces: Any, ws: str, error: str = START_FAILED) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___ test_a_listing_row_moved_meanwhile_is_a_change_meanwhile_not_a_migration ___
voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:67: in test_a_listing_row_moved_meanwhile_is_a_change_meanwhile_not_a_migration
    assert renamed == (409, CHANGED_MEANWHILE)
E   assert (409, 'This w...it to writes') == (409, 'The wo...nd try again')
E     
E     At index 1 diff: "This workspace is still being set up by the deployment's move into workspaces: it can be deleted once that move opens it to writes" != 'The workspace changed while the delete was being requested. Reload and try again'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_listing_row_moved_meanwhile_is_a_change_meanwhile_not_a_migration
========================= 2 failed, 5 passed in 5.35s ==========================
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

============================== 1 passed in 1.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 1.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_workspaces_delete_belt.py .            [100%]

============================== 1 passed in 1.63s ===============================
```

## Reasons

A rename moves the listing row to a new sort key after the request read the name: the transaction's listing entry finds no row, META still active. That is a change meanwhile (a reload settles it), never LISTING_NOT_ACTIVE. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
