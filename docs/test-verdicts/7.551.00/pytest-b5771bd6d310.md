---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
digest: 373a0e8e2b7e576a82031bdf3857290c3e10560123d339a40615ed872ebca4bb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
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

a failed freeze read is counted under a metric name the alarm does not watch (Refitted at train 55, 7.576.00, to the code as 7.575.00's fix left it: the same break of the same rule; the catch-all in _state now calls _logged_closed instead of _logged; it is still the same line with the same metric keyword.)

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -469,1 +469,1 @@
-        _logged_closed(_UNREADABLE[reason], metric='DeploymentFreezeUnreadable', error=error, reason=reason)
+        _logged_closed(_UNREADABLE[reason], metric='DeploymentFreezeReadFailed', error=error, reason=reason)  # voc-eval break
```

## Red

```
_ test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time _
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:612: in test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
    assert [c.kwargs['name'] for c in metrics.add_metric.call_args_list] == [
E   AssertionError: assert ['DeploymentF...WriteRefused'] == ['DeploymentF...WriteRefused']
E     
E     At index 0 diff: 'DeploymentFreezeReadFailed' != 'DeploymentFreezeUnreadable'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **Tests the item.** A failed read refuses the write logged by the errors type and reads again next time.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a failed freeze read is counted under a metric name the alarm does not watch), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports, which moved its digest. The Break is the earlier verdict's own changed lines, refitted to the file as it is now (only their context moved). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 1538fac19 as 7.551.00, taken for voc-eval/248 (voc-lead's 18:29, which gave the evaluators 7.576.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
