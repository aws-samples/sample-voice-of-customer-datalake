---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

a failed freeze read is counted under a metric name the alarm does not watch

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -412,7 +412,7 @@
                 error=unreadable.__cause__ or unreadable, reason=reason)
         return DeploymentMoving()
     except Exception as error:  # noqa: BLE001 - any failure to tell is read as frozen (fail closed)
-        _logged(_UNREADABLE[reason], metric='DeploymentFreezeUnreadable', error=error, reason=reason)
+        _logged(_UNREADABLE[reason], metric='DeploymentFreezeReadFailed', error=error, reason=reason)  # voc-eval break
         return DeploymentMoving()
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:559: in test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
E   AssertionError: assert ['DeploymentF...WriteRefused'] == ['DeploymentF...WriteRefused']
E     
E     At index 0 diff: 'DeploymentFreezeReadFailed' != 'DeploymentFreezeUnreadable'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A failed read refuses the write logged by the errors type and reads again next time.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a failed freeze read is counted under a metric name the alarm does not watch), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports, which moved its digest. The Break is the earlier verdict's own changed lines, refitted to the file as it is now (only their context moved). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
