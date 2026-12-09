---
item: 7.496.00
test: voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `if mark_names_without_a_guard(workspaces) == scope.ws:` became `if False:  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -472,7 +472,7 @@
         # is not concerned. The mark is read strictly here (voc-lead's carry review): a malformed one as well is the
         # double fault (GuardAndMarkFaulty), where nothing tells which workspace is default, so every job by these
         # fields stops, named, rather than one of them walking default only
-        if mark_names_without_a_guard(workspaces) == scope.ws:
+        if False:  # voc-eval3 break
             raise FaultyGuard('the slug guard names no workspace while the cut-over mark names this one')
         as_deployment = False
     else:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only _
voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py:59: in test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
    _defaults_own_job_under_a_broken_guard_fails(aws, worker_context, writes_open=False)
voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py:51: in _defaults_own_job_under_a_broken_guard_fails
    assert result['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed

FAILED voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py::test_defaults_own_erasure_by_name_under_a_broken_guard_ends_failed_never_walking_default_only
========================= 4 failed, 12 passed in 4.59s =========================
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

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_guard_fault_erasure.py .    [100%]

============================== 1 passed in 0.40s ===============================
```

## Reasons

The reverse reach (7.469.00's ``_as_the_deployment``): with no guard naming a workspace while the mark names default, default's job by name would walk default only and miss the deployment's originals; it stops, named. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
