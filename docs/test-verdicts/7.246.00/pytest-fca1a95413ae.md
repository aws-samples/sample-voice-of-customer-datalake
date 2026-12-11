---
item: 7.246.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_run_still_going_or_waiting_for_a_person_keeps_the_wait_pending[needs_human]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_run_still_going_or_waiting_for_a_person_keeps_the_wait_pending[needs_human]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

A run still going ends the agent-run wait as done.

```diff
diff --git a/voc-datalake/lambda/agents/plan_waits.py b/voc-datalake/lambda/agents/plan_waits.py
--- a/voc-datalake/lambda/agents/plan_waits.py
+++ b/voc-datalake/lambda/agents/plan_waits.py
@@ -85,7 +85,7 @@
     'project_job': _Target('jobs', (_project_job_partition, 'project_id'), ('JOB#', 'job_id'),
                            frozenset({'completed'}), frozenset({'failed'}), 'The project job failed.'),
     'agent_run': _Target('agents', (_agent_partition, 'agent_id'), ('RUN#', 'run_id'),
-                         frozenset({'completed'}), frozenset({'failed', 'cancelled'}),
+                         frozenset({'completed', 'running', 'needs_human'}), frozenset({'failed', 'cancelled'}),
                          'The agent run failed or was cancelled.'),
 }
 #: The kinds whose rows a workspace's run writes in that workspace (``WS#{ws}#SOURCE_RUN#…``, ``…#SCRAPER_RUN#…``): a
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_run_still_going_or_waiting_for_a_person_keeps_the_wait_pending[needs_human] _
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:54: in test_a_run_still_going_or_waiting_for_a_person_keeps_the_wait_pending
    assert poll(WAIT, RESOLVED, workspace=None) == WaitResult('pending')
E   AssertionError: assert WaitResult(st...}, error=None) == WaitResult(st...}, error=None)
E     
E     Omitting 1 identical items, use -vv to show
E     Differing attributes:
E     ['status', 'outputs']
E     
E     Drill down into differing attribute status:
E       status: 'done' != 'pending'...
E     
E     ...Full output truncated, use '-vv' to show
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_run_still_going_or_waiting_for_a_person_keeps_the_wait_pending[needs_human]
============================== 1 failed in 0.35s ===============================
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

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]

============================== 1 passed in 0.31s ===============================
```

## Reasons

- **Tests the item.** A run still going or waiting for a person keeps the wait pending.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected outcomes, errors and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a run still going ends the agent-run wait as done), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/157 on voc-lead's carry of voc-mp-e's 13d33b19c as 7.246.00 (tree de2394c9, at 033be5937), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/164 on voc-lead's carry of 7.252.00 (tree 939c72e4, at 7ee7d0a6f): the release reshapes tests in this file (3387716d0: the cross-agent wait test, the choice refusals' status asserted before their error), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 29 (at e1b8b3850) as 7.246.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree ef03e128), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
