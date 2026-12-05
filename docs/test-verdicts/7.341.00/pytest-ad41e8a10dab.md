---
item: 7.341.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
digest: 7a7ea5c4209288b001bd3fc0f522c27334846beb325b2be453e9bdecefc8eb2c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, follow-ups 2, behind the projects' switch: the settings worker reads a workspace's design-tool tokens, strictly, only for a reference kind that uses them (Figma, GitHub), so an upload's refresh never fails on an unreadable token store; and no design worker (the settings worker's refresh, voc-design-capture's capture and its logo render) writes anything in a workspace that is not active: each checks the workspace's META status first, skips without a status check (fail closed), and fails on a status read that fails.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
```

## Break

The settings worker's refresh check dropped (`… and False` on its guard in `shared/design_references.py` `process_reference_event`). In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/design_references.py b/voc-datalake/lambda/shared/design_references.py
index e6c94f9b6..731cdbbd0 100644
--- a/voc-datalake/lambda/shared/design_references.py
+++ b/voc-datalake/lambda/shared/design_references.py
@@ -710,7 +710,7 @@ def process_reference_event(table: Any, event: Mapping[str, Any],
     except ValueError:
         logger.warning('Design reference refresh skipped (the event names no valid workspace)')
         return {'status': 'skipped'}
-    if not workspace_may_be_written(workspace, workspace_active):
+    if not workspace_may_be_written(workspace, workspace_active) and False:
         logger.info('Design reference refresh skipped (the workspace is not active)')
         return {'status': 'skipped'}
     ref_id = event.get('ref_id')
```

## Red

The test run alone on this break; red at its own assertion:

```
____ test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active ____
voc-datalake/lambda/api/test/test_design_objects_workspace.py:457: in test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
    assert (deleting, unchecked, fetched, _rows()) == ({'status': 'skipped'}, {'status': 'skipped'}, [], before)
E   AssertionError: assert ({'status': '...oal'}]}, ...]) == ({'status': '...oal'}]}, ...])
E     
E     At index 0 diff: {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
======================== 1 failed, 130 passed in 16.46s ========================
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

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_design_objects_workspace.py .          [100%]

============================== 1 passed in 0.79s ===============================
```

## Reasons

Judged again after voc-eval3's REJECT of its first version (96b78be9d, working number 7.349.00, at df3b7bf75: its stub returned None, so every break crashed before the assertion; recorded in that commit's records and in voc-lead.md's 14:32 line; the gate keeps a REJECT only at the digest it rejected, so it is not carried into this registry): 84e6fc5e5 makes the stubbed `process_reference` answer `{'status': 'ready'}`, so a break that lets the refresh run now reaches the assertion and fails it there, not in the product's log line. The isolation case of the settings worker: a workspace whose META status is not active gets no refresh (the answer `skipped`, no fetch, every row as before), and so does an event with no status check (fail closed). Real worker path over moto's tables. Red at its assertion on the refresh's own check dropped (shown), and also on the shared check always answering active and on no check failing open (both run, both red at the same assertion).
