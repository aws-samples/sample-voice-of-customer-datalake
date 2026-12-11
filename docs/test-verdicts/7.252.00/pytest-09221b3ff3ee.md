---
item: 7.252.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_agents_run_of_the_same_id_is_not_read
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

A plan's agent-run wait reads the run it named in the named agent's own partition and under its run's key: another agent's run of the same id is never read (7.246.00's rule, its test reshaped so it can fail).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_agents_run_of_the_same_id_is_not_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7ee7d0a6f, the carry's base.

## Break

An agent-run wait reads the run under a `JOB#` sort key, not `RUN#`.

```diff
diff --git a/voc-datalake/lambda/agents/plan_waits.py b/voc-datalake/lambda/agents/plan_waits.py
--- a/voc-datalake/lambda/agents/plan_waits.py
+++ b/voc-datalake/lambda/agents/plan_waits.py
@@ -84,7 +84,7 @@
                            'The scraper run failed.'),
     'project_job': _Target('jobs', (_project_job_partition, 'project_id'), ('JOB#', 'job_id'),
                            frozenset({'completed'}), frozenset({'failed'}), 'The project job failed.'),
-    'agent_run': _Target('agents', (_agent_partition, 'agent_id'), ('RUN#', 'run_id'),
+    'agent_run': _Target('agents', (_agent_partition, 'agent_id'), ('JOB#', 'run_id'),
                          frozenset({'completed'}), frozenset({'failed', 'cancelled'}),
                          'The agent run failed or was cancelled.'),
 }
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_another_agents_run_of_the_same_id_is_not_read ______________
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:71: in test_another_agents_run_of_the_same_id_is_not_read
    assert poll(WAIT, RESOLVED, workspace=None) == WaitResult('done', {'status': 'completed'})
E   AssertionError: assert WaitResult(st...}, error=None) == WaitResult(st...}, error=None)
E     
E     Omitting 1 identical items, use -vv to show
E     Differing attributes:
E     ['status', 'outputs']
E     
E     Drill down into differing attribute status:
E       status: 'pending' != 'done'...
E     
E     ...Full output truncated, use '-vv' to show
=========================== short test summary info ============================
FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_agents_run_of_the_same_id_is_not_read
============================== 1 failed in 0.33s ===============================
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

============================== 1 passed in 0.33s ===============================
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

- **Tests the item.** Another agent's run of the same id is not read.
- **Real path.** The real plan waits (`agents/plan_waits.py`) over the suite's moto agents table; nothing of the read mocked.
- **Not a tautology.** The expected result (`done`, from the named agent's `completed` row) is the test's literal.
- **Fails on the break.** With the break (an agent-run wait reads the run under a `JOB#` sort key, not `RUN#`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/164 on voc-lead's carry of voc-mp-e's 3387716d0 as 7.252.00 (tree 939c72e4, at 7ee7d0a6f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 29 (at e1b8b3850) as 7.252.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree ef03e128), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
