---
item: 7.483.00
test: voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_mark_naming_a_workspace_that_is_not_the_guards_never_lets_it_reach_the_deployment
digest: 74a1a4545c55c4a846fa32047ae7768c50604f068b8888548beaca01df6d3bfd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over: under the freeze, a mark naming another workspace than the slug guard's default stops a deployment erasure, named, instead of letting it miss default's copies (7.505.00's review…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_mark_naming_a_workspace_that_is_not_the_guards_never_lets_it_reach_the_deployment
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `as_deployment = guard_default(workspaces) == scope.ws and marks_the_default(workspaces, scope.ws)` became `as_deployment = marks_the_default(workspaces, scope.ws)  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -460,7 +460,7 @@
     # as the deployment (a mark naming any other workspace never lets it reach the deployment's own items); for that
     # default the mark is read strictly, so a malformed one, or one naming another workspace, fails the job, named
     # (MalformedMark), never read as no mark, which would walk default only and miss the originals
-    as_deployment = guard_default(workspaces) == scope.ws and marks_the_default(workspaces, scope.ws)
+    as_deployment = marks_the_default(workspaces, scope.ws)  # voc-eval3 break
     if carried and not as_deployment:
         raise ValueError('The run was carried as the deployment of a workspace no mark names')
     if as_deployment and not carried and run['generation'] > 0:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_mark_naming_a_workspace_that_is_not_the_guards_never_lets_it_reach_the_deployment _
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py:84: in test_a_mark_naming_a_workspace_that_is_not_the_guards_never_lets_it_reach_the_deployment
    assert 'jane' in _left(aws)   # the deployment's own items never reached at another workspace's request
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'jane' in {'john'}
E    +  where {'john'} = _left({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})

FAILED voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_mark_naming_a_workspace_that_is_not_the_guards_never_lets_it_reach_the_deployment
========================= 2 failed, 4 passed in 1.10s ==========================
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

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]

============================== 1 passed in 0.48s ===============================
```

## Reasons

`test_a_mark_naming_a_workspace_that_is_not_the_guards_never_lets_it_reach_the_deployment`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
