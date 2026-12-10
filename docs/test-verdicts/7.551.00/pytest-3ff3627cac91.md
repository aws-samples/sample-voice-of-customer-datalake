---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]
digest: d8d0d37907d8e3518dd275bbdabe9ff528fcec40bd869f96349f125c2f41cd42
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

a guard naming no workspace under the freeze is accepted as none instead of raising, so writes in every workspace go on

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -196,9 +196,7 @@
             guarded = self._read_guard()
         except Exception as error:
             raise GuardUnreadable from error
-        if guarded is None:
-            raise GuardUnreadable
-        return guarded
+        return guarded  # voc-eval break
 
 
 def _workspaces_table() -> Any:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:240: in test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted
E   AssertionError: assert False is True
E    +  where False = <function write_refused at 0xf80a462a83b0>('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
E    +    where <function write_refused at 0xf80a462a83b0> = deployment_freeze.write_refused
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A faulty guard refuses a write in any workspace logged and counted.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a guard naming no workspace under the freeze is accepted as none instead of raising, so writes in every workspace go on), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
