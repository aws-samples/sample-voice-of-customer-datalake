---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]
digest: 373a0e8e2b7e576a82031bdf3857290c3e10560123d339a40615ed872ebca4bb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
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
@@ -336,9 +336,7 @@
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
_ test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace] _
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:505: in test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted
    assert deployment_freeze.refusal(OTHER) is not None
E   AssertionError: assert None is not None
E    +  where None = <function refusal at 0xece4dbea47d0>('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
E    +    where <function refusal at 0xece4dbea47d0> = deployment_freeze.refusal
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted[names-no-workspace]
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **Tests the item.** A faulty guard refuses a write in any workspace logged and counted.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a guard naming no workspace under the freeze is accepted as none instead of raising, so writes in every workspace go on), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_deployment_freeze.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.551.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
