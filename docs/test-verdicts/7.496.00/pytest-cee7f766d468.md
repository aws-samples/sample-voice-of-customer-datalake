---
item: 7.496.00
test: voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
digest: 2f7de22d4c6f4413cc7a838f113deb81412362dda87805ad7d2c4bf2f2580c27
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

3h-M3, the cut-over: under M3's freeze, a slug guard row that names no workspace stops a deployment erasure, named, instead of letting it miss default's copies (7.483.00's review F-1 and S-1; voc-lead's 13:3x decision…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
```

## Break

In `voc-datalake/lambda/shared/migration_mark.py`, `what_to_do: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "` became `what_to_do_unused: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/migration_mark.py b/voc-datalake/lambda/shared/migration_mark.py
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -56,7 +56,7 @@
     removed alone would leave a frozen, active default no erasure reaches). A ``MalformedMark``, so every reader that
     stops on one stops on it."""
 
-    what_to_do: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "
+    what_to_do_unused: ClassVar[str] = ("the default slug's guard (SLUG#default / META in voc-workspaces) names no workspace "  # voc-eval3 break
                                  "while the deployment's cut-over (its freeze or its mark) stands: ask the operator "
                                  "running the cut-over to restore its workspace_id to default's id (M2's create-default "
                                  'run record, MIGRATION#runs), leaving any mark as it is, then run the job again')
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it _
voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py:37: in test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
    assert MalformedMark.what_to_do not in job['error']   # never the mark's text: correcting the mark cannot fix this
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert 'the deploym...he job again' not in 'Run failed ...he job again'
E     
E     "the deployment's c...n run the job again" is contained here:
E       Run failed (FaultyGuard): the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator running the cut-over to correct it (MIGRATION#mark in voc-workspaces, to name the guard's workspace; no run of M3 rewrites a mark, and removing it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again

FAILED voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it
========================= 1 failed, 15 passed in 2.63s =========================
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

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

`test_a_deployment_erasure_meeting_a_guard_naming_no_workspace_ends_failed_saying_to_restore_it`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
