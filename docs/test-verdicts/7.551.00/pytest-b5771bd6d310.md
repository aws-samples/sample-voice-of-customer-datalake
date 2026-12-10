---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

a failed freeze read is counted under a metric name the alarm does not watch

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -297,7 +297,7 @@
                 error=unreadable.__cause__ or unreadable, reason=reason)
         return DeploymentMoving()
     except Exception as error:  # noqa: BLE001 - any failure to tell is read as frozen (fail closed)
-        _logged(_UNREADABLE[reason], metric='DeploymentFreezeUnreadable', error=error, reason=reason)
+        _logged(_UNREADABLE[reason], metric='DeploymentFreezeReadFailed', error=error, reason=reason)  # voc-eval break
         return DeploymentMoving()
     return DeploymentMoving() if state.refuses(workspace) else None
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py F              [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze.py:347: in test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
E   AssertionError: assert ['DeploymentF...WriteRefused'] == ['DeploymentF...WriteRefused']
E     
E     At index 0 diff: 'DeploymentFreezeReadFailed' != 'DeploymentFreezeUnreadable'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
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
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze.py .              [100%]
========================= 1 passed, 1 warning in 0.35s =========================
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
