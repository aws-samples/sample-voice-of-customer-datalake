---
item: 7.236.00
test: voc-datalake/lambda/agents/test/test_plan_retry.py::test_the_journal_carries_the_error_not_the_title
digest: 0e3d82e9e694c47d167ffb443a0dbb10b6af4d51cf3394872425cc891d7d79ca
verdict: ACCEPT
evaluator: voc-eval/144
author: voc-mp-d/author
sha: 71a653659
tree: a722ddb6341980f8dabeba0964c00378568b375f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_retry.py::test_the_journal_carries_the_error_not_the_title
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 71a653659, the carry's base.

## Break

The journal names the step's title, not its error.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_execution.py b/voc-datalake/lambda/agents/conductor/plan_execution.py
--- a/voc-datalake/lambda/agents/conductor/plan_execution.py
+++ b/voc-datalake/lambda/agents/conductor/plan_execution.py
@@ -328,7 +328,7 @@
     # A finished methodology step's row also carries what it skipped, like an agent run's (agents/run_methodology.py).
     block = methodology.compact(outcome.get('methodology')) if kind == 'step_finished' else None
     # A failure is journalled with its error (the person reads why), anything else with the step's title.
-    plan_state.journal(plan_id, kind, note or str(state.definitions[step_id].get('title') or step_id),
+    plan_state.journal(plan_id, kind, str(state.definitions[step_id].get('title') or step_id),
                        now=state.now, step_id=step_id, meta=state.meta,
                        **({} if block is None else {'methodology_block': block}))
     return {}
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py F                     [100%]
voc-datalake/lambda/agents/test/test_plan_retry.py:237: in test_the_journal_carries_the_error_not_the_title
E   AssertionError: assert [('s1', 'Run create_project')] == [('s1', 'Project name taken')]
E     
E     At index 0 diff: ('s1', 'Run create_project') != ('s1', 'Project name taken')
E     Use -v to get more diff
FAILED voc-datalake/lambda/agents/test/test_plan_retry.py::test_the_journal_carries_the_error_not_the_title
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `plan_execution.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py .                     [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py .                     [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py .                     [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The journal carries the error not the title.
- **Real path.** The real conductor (`plan_execution.prepare`/`record`, `plan_decide`) and the real plans store over the moto world of the plan fixtures, the approve route through the agents API's own resolver; only the state machine and voc-plan-step's answers are the fixtures' stand-ins.
- **Not a tautology.** The expected statuses, errors, offers and writes are the test's literals over its own plan, not values computed.
- **Fails on the break.** With the break (the journal names the step's title, not its error), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/144 on voc-lead's carry of voc-mp-d's 0ba944d39 as 7.236.00 (tree a722ddb6, at 71a653659), recorded at the landing's tree (its file changed there: the final-flag assertion, the store's once test): the Break, Red and Green above are this run's.
