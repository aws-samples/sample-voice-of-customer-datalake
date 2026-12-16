---
item: 7.483.00
test: voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
digest: 5bc412bc09beea0e0178611c300cce97d0c0e1b33280fdf0290169a12b94a970
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `what_to_do = type(e).what_to_do if isinstance(e, (registries.NeedsAnAdmin, MalformedMark)) else None` became `what_to_do = type(e).what_to_do if isinstance(e, registries.NeedsAnAdmin) else None  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1634,1 +1634,1 @@
-        what_to_do = type(e).what_to_do if isinstance(e, (registries.NeedsAnAdmin, MalformedMark,
+        what_to_do = type(e).what_to_do if isinstance(e, (registries.NeedsAnAdmin,  # voc-eval2 break
```

## Red

```
_ test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py:34: in test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
    assert MalformedMark.what_to_do in job['error']   # the fixed text: ask the operator to correct the mark, then run it again
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   assert "the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator runni...emoving it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again" in 'Run failed (MalformedMark)'
E    +  where "the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator runni...emoving it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again" = MalformedMark.what_to_do
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

`test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.483.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Refitted** by voc-eval2/1 at 4876bdbff: the Break above is the earlier one's rule on train 65's code (The isinstance tuple grew to five lines (engineering and voice-scratch classes); MalformedMark is dropped from its first line); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
