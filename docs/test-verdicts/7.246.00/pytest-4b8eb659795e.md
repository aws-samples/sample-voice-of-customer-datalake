---
item: 7.246.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_workspace_plans_agent_run_wait_fails_without_a_read
digest: df99a725d6c8a8c0b742b6ed54a71b74aa25c46d953a49b782a69ff511e36365
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

A plan can wait for an agent run it started: a run_agent step, then an agent_run wait on its run (the agent its run step runs, the run_id that step output, after it), checked alike in Python and TypeScript; the wait ends when the run completes, fails when it fails, is cancelled or a person stopped it, stays pending while it runs or waits for a person, and times out naming the run; a workspace plan's agent-run wait fails without a read; each agent run a plan started counts toward its jobs cap; the plan card labels the wait in every language.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_workspace_plans_agent_run_wait_fails_without_a_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) A workspace plan's agent-run wait is read (no deployment-only refusal).

```diff
diff --git a/voc-datalake/lambda/agents/plan_waits.py b/voc-datalake/lambda/agents/plan_waits.py
index c159b2638..fd4eb4dc1 100644
--- a/voc-datalake/lambda/agents/plan_waits.py
+++ b/voc-datalake/lambda/agents/plan_waits.py
@@ -100,7 +100,7 @@ SEAM_KINDS: Final = frozenset({'project_job'})
 #: agent_runs_scope.py, 3g3-r2c): a plan approved in any other workspace refuses to wait on one, never reading the
 #: deployment's row instead; one approved in that workspace waits on its run there
 #: (agents/conductor/plan_decide.py ``_wait_workspace``).
-RUN_SCOPE_KINDS: Final = frozenset({'agent_run'})
+RUN_SCOPE_KINDS: Final = frozenset()  # voc-eval3 break
 AGENT_RUN_NOT_IN_WORKSPACE: Final = ('An agent run can be waited for only outside a workspace, or in the workspace '
                                      'agents run in: the default one, once it has moved.')
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__________ test_a_workspace_plans_agent_run_wait_fails_without_a_read __________
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:101: in test_a_workspace_plans_agent_run_wait_fails_without_a_read
    assert plan_decide._poll_wait(_workspace_wait_state(), 's2') is True
E   AssertionError: assert False is True
E    +  where False = <function _poll_wait at 0xf1928122eda0>(PlanState(meta={'plan_id': 'pl_000000000001', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, rows={'s1': {'status':...', 'timeout_minutes': 30}}}, order=['s1', 's2'], now=datetime.datetime(2026, 3, 2, 9, 1, tzinfo=datetime.timezone.utc)), 's2')
E    +    where <function _poll_wait at 0xf1928122eda0> = plan_decide._poll_wait
E    +    and   PlanState(meta={'plan_id': 'pl_000000000001', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}, rows={'s1': {'status':...', 'timeout_minutes': 30}}}, order=['s1', 's2'], now=datetime.datetime(2026, 3, 2, 9, 1, tzinfo=datetime.timezone.utc)) = _workspace_wait_state()
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_workspace_plans_agent_run_wait_fails_without_a_read
============================== 1 failed in 0.19s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.15s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.16s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.16s ===============================
```

## Reasons

- **Tests the item.** A workspace plans agent run wait fails without a read.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected outcomes, errors and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a workspace plan's agent-run wait is read (no deployment-only refusal)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/157 on voc-lead's carry of voc-mp-e's 13d33b19c as 7.246.00 (tree de2394c9, at 033be5937), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/164 on voc-lead's carry of 7.252.00 (tree 939c72e4, at 7ee7d0a6f): the release reshapes tests in this file (3387716d0: the cross-agent wait test, the choice refusals' status asserted before their error), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 29 (at e1b8b3850) as 7.246.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
