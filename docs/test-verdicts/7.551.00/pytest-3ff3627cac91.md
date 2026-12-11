---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]
digest: 80489debdadfd1f11b8373c7af822cc2b9204921db4cb49a510a021d1de38d8c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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
@@ -297,9 +297,7 @@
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
voc-datalake/lambda/shared/test/test_deployment_freeze.py:452: in test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted
E   AssertionError: assert False is True
E    +  where False = <function write_refused at 0xe4ae26385220>('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
E    +    where <function write_refused at 0xe4ae26385220> = deployment_freeze.write_refused
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.60s =========================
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
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_deployment_freeze.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
