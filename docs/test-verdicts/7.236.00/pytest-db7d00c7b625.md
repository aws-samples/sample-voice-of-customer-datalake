---
item: 7.236.00
test: voc-datalake/lambda/agents/test/test_plan_retry.py::test_a_state_machine_error_offers_a_retry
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_retry.py::test_a_state_machine_error_offers_a_retry
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 71a653659, the carry's base.

## Break

The state machine's error fails the step at once, with no retry offered.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_execution.py b/voc-datalake/lambda/agents/conductor/plan_execution.py
--- a/voc-datalake/lambda/agents/conductor/plan_execution.py
+++ b/voc-datalake/lambda/agents/conductor/plan_execution.py
@@ -365,7 +365,7 @@
         # The error's name only: its Cause may quote what the step read. A Lambda that stopped may have written first
         # (the Map retries only throttles), so its retry card says to look before running it again.
         name = str(error.get('Error') or 'Error')[:100]
-        kind, note = _record_failed(state, step_id, INTERNAL_ERROR.format(name=name), retry=True,
+        kind, note = _record_failed(state, step_id, INTERNAL_ERROR.format(name=name), retry=False,
                                     offer_note=MAY_HAVE_WRITTEN)
         if kind != UNCHANGED:
             plan_state.journal(plan_id, kind, note or name, now=state.now, step_id=step_id, meta=state.meta)
```

## Red

```
__________________ test_a_state_machine_error_offers_a_retry ___________________
<scratch>/voc-datalake/lambda/agents/test/test_plan_retry.py:120: in test_a_state_machine_error_offers_a_retry
    assert row['status'] == ps.STEP_NEEDS_APPROVAL
E   AssertionError: assert 'failed' == 'needs_approval'
E     
E     - needs_approval
E     + failed
FAILED <scratch>/voc-datalake/lambda/agents/test/test_plan_retry.py::test_a_state_machine_error_offers_a_retry
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/test/test_plan_retry.py::test_a_state_machine_error_offers_a_retry
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.33s ===============================
```

## Reasons

- **Tests the item.** A state machine error offers a retry.
- **Real path.** The real conductor (`plan_execution.prepare`/`record`, `plan_decide`) and the real plans store over the moto world of the plan fixtures, the approve route through the agents API's own resolver; only the state machine and voc-plan-step's answers are the fixtures' stand-ins.
- **Not a tautology.** The expected statuses, errors, offers and writes are the test's literals over its own plan, not values computed.
- **Fails on the break.** With the break (the state machine's error fails the step at once, with no retry offered), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/144 on voc-lead's carry of voc-mp-d's 0ba944d39 as 7.236.00 (tree a722ddb6, at 71a653659), recorded at the landing's tree (its file changed there: the final-flag assertion, the store's once test): the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.236.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
