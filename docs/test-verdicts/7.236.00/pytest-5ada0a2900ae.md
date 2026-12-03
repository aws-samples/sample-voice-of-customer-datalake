---
item: 7.236.00
test: voc-datalake/lambda/agents/test/test_plan_retry.py::test_a_retry_nobody_approves_fails_after_30_minutes_with_its_error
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_retry.py::test_a_retry_nobody_approves_fails_after_30_minutes_with_its_error
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 71a653659, the carry's base.

## Break

A retry nobody approves fails with the paused write's timeout, not its own error.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_decide.py b/voc-datalake/lambda/agents/conductor/plan_decide.py
--- a/voc-datalake/lambda/agents/conductor/plan_decide.py
+++ b/voc-datalake/lambda/agents/conductor/plan_decide.py
@@ -141,7 +141,7 @@
 def _unapproved_error(row: Mapping[str, Any]) -> str:
     """A pause nobody resolved in time: a failed step's retry keeps the step's own error."""
     minutes = int(APPROVAL_TIMEOUT.total_seconds() // 60)
-    if ps.is_retry(row):
+    if False:
         prefix = f'No one approved the retry within {minutes} minutes:'
         return f"{prefix} {row.get('error') or ''}"[:ps.MAX_ERROR_CHARS].strip()
     return f'No one approved the paused write within {minutes} minutes.'
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py F                     [100%]
voc-datalake/lambda/agents/test/test_plan_retry.py:223: in test_a_retry_nobody_approves_fails_after_30_minutes_with_its_error
E   AssertionError: assert 'No one appro...n 30 minutes.' == 'No one appro...ct name taken'
E     
E     - No one approved the retry within 30 minutes: Project name taken
E     + No one approved the paused write within 30 minutes.
FAILED voc-datalake/lambda/agents/test/test_plan_retry.py::test_a_retry_nobody_approves_fails_after_30_minutes_with_its_error
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `plan_decide.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py .                     [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py .                     [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_retry.py .                     [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A retry nobody approves fails after 30 minutes with its error.
- **Real path.** The real conductor (`plan_execution.prepare`/`record`, `plan_decide`) and the real plans store over the moto world of the plan fixtures, the approve route through the agents API's own resolver; only the state machine and voc-plan-step's answers are the fixtures' stand-ins.
- **Not a tautology.** The expected statuses, errors, offers and writes are the test's literals over its own plan, not values computed.
- **Fails on the break.** With the break (a retry nobody approves fails with the paused write's timeout, not its own error), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/144 on voc-lead's carry of voc-mp-d's 0ba944d39 as 7.236.00 (tree a722ddb6, at 71a653659), recorded at the landing's tree (its file changed there: the final-flag assertion, the store's once test): the Break, Red and Green above are this run's.
