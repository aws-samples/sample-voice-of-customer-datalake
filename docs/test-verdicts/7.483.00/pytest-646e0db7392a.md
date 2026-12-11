---
item: 7.483.00
test: voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
digest: c3c483aab5639ce4d690bdb7d411a41b3680fcd09e699b85113ef3af6198546d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1548,7 +1548,7 @@
     except (*_AWS_ERRORS, ValueError, RuntimeError) as e:
         failure = type(e).__name__
         # An admin's next steps (7.93.00): the class's own fixed text, never the exception's message.
-        what_to_do = type(e).what_to_do if isinstance(e, (registries.NeedsAnAdmin, MalformedMark)) else None
+        what_to_do = type(e).what_to_do if isinstance(e, registries.NeedsAnAdmin) else None  # voc-eval3 break
     except Exception as e:
         # Unexpected (round 2, R2-2): counted by the alarm too, its lineage owed, then raised as before.
         registries.emit(registries.FAILED_METRIC, type(e).__name__)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py F     [100%]
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py:34: in test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
E   assert "the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator runni...emoving it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again" in 'Run failed (MalformedMark)'
E    +  where "the deployment's cut-over mark is faulty (it names no workspace the default slug guard holds): ask the operator runni...emoving it is M4's rollback, once built, which returns default to migrating in the same write), then run the job again" = MalformedMark.what_to_do
FAILED voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py::test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_mark_fault_erasure.py .     [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_deployment_erasure_meeting_a_mark_for_another_workspace_ends_failed_saying_what_to_do`: as its name says. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.483.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
