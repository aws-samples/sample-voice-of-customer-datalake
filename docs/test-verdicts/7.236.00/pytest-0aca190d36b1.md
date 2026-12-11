---
item: 7.236.00
test: voc-datalake/lambda/agents/test/test_plan_retry.py::test_an_approved_retry_of_the_write_the_step_tried_runs_exactly_that_write
digest: 90627321b2d42b65c5afc530528b5724a51818ab861a29c34a21b4d7424a450e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

A failed plan step says why and offers one retry: the first failure a retry may get past (a write the API could not take, a timeout, the state machine's error) pauses the step on its one retry, its dependents waiting; a pinned retry re-sends exactly the write it sent (or the write the approver approved); refusals that would repeat are final, with no retry offered; a declined retry, a second failure or 30 minutes without an answer fails the step with its error, redacted and trimmed in the step, the journal and the summary; the web app shows the retry with its own copy, warns when a pinned retry writes again, and announces it as a failure, not an approval.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_retry.py::test_an_approved_retry_of_the_write_the_step_tried_runs_exactly_that_write
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 71a653659, the carry's base.

## Break

The write the step tried is not passed to the offer: a retry runs the plan's write as planned.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_execution.py b/voc-datalake/lambda/agents/conductor/plan_execution.py
--- a/voc-datalake/lambda/agents/conductor/plan_execution.py
+++ b/voc-datalake/lambda/agents/conductor/plan_execution.py
@@ -352,7 +352,7 @@
     if status == 'failed':
         # `final`: voc-plan-step knows a retry would fail the same way (the tool cannot run, a missing output).
         return _record_failed(state, step_id, result.get('error'), retry=result.get('final') is not True,
-                              tried=result.get('tried'))
+                              tried=None)
     return _record_failed(state, step_id, 'The step returned an unexpected result.')
 
 
```

## Red

```
__ test_an_approved_retry_of_the_write_the_step_tried_runs_exactly_that_write __
<scratch>/voc-datalake/lambda/agents/test/test_plan_retry.py:174: in test_an_approved_retry_of_the_write_the_step_tried_runs_exactly_that_write
    assert (pending['args'], pending['pinned']) == (args, True)
E   AssertionError: assert ({'name': 'A'}, False) == ({'name': 'A'... step'}, True)
E     
E     At index 0 diff: {'name': 'A'} != {'name': 'A', 'description': 'Written by the step'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/test/test_plan_retry.py::test_an_approved_retry_of_the_write_the_step_tried_runs_exactly_that_write
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/test/test_plan_retry.py::test_an_approved_retry_of_the_write_the_step_tried_runs_exactly_that_write
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** An approved retry of the write the step tried runs exactly that write.
- **Real path.** The real conductor (`plan_execution.prepare`/`record`, `plan_decide`) and the real plans store over the moto world of the plan fixtures, the approve route through the agents API's own resolver; only the state machine and voc-plan-step's answers are the fixtures' stand-ins.
- **Not a tautology.** The expected statuses, errors, offers and writes are the test's literals over its own plan, not values computed.
- **Fails on the break.** With the break (the write the step tried is not passed to the offer: a retry runs the plan's write as planned), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/144 on voc-lead's carry of voc-mp-d's 0ba944d39 as 7.236.00 (tree a722ddb6, at 71a653659), recorded at the landing's tree (its file changed there: the final-flag assertion, the store's once test): the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.236.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
