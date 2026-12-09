---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_once_deleting_default_is_out_of_the_erasures_reach_the_named_d5_window
digest: 40fb669bff340ea589729a43c8cf402c297d29f4152e45a298e3b9ffd2e92301
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_once_deleting_default_is_out_of_the_erasures_reach_the_named_d5_window
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `if status == MIGRATING:` became `if status in (MIGRATING, 'deleting'):  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -248,7 +248,7 @@
             raise FaultyGuard('the slug guard names no workspace under the cut-over freeze')
         return None
     status = _status(table, holder)
-    if status == MIGRATING:
+    if status in (MIGRATING, 'deleting'):  # voc-eval3 break
         return holder
     # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
     if not deployment_frozen(table):
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheDiscard.test_once_deleting_default_is_out_of_the_erasures_reach_the_named_d5_window _
voc-datalake/lambda/shared/test/test_workspace_discard.py:142: in test_once_deleting_default_is_out_of_the_erasures_reach_the_named_d5_window
    assert migrating_default(world.workspaces) is None
E   AssertionError: assert 'ws_01M9DASG3MHKD74YP9SXTBVX0H' is None
E    +  where 'ws_01M9DASG3MHKD74YP9SXTBVX0H' = migrating_default(dynamodb.Table(name='voc-workspaces'))
E    +    where dynamodb.Table(name='voc-workspaces') = World(workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), default='ws_01M9DASG3MHKD74YP9SXTBVX0H', invoke=<MagicMock id='275192702662512'>).workspaces

FAILED voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_once_deleting_default_is_out_of_the_erasures_reach_the_named_d5_window
========================= 1 failed, 30 passed in 3.45s =========================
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

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

TENETS.md D5's named window (7.518.00): the erasure walks reach the migration's default through ``migrating_default``, which no longer finds it once the discard flips it, so the delete's own sweep is what removes every copy left; the lock held from the flip to the first page keeps a deployment erasure out. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
