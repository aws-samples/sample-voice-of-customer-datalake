---
item: 7.252.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_agents_run_of_the_same_id_is_not_read
digest: ad3b1f48da5c61152cbec83a25a42ad6b2d676c11950db3361b2c84117034a97
verdict: ACCEPT
evaluator: voc-eval/164
author: voc-mp-e/author
sha: 7ee7d0a6f
tree: 939c72e4fa8ba1f1ab2659cae719364b84cb30ed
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

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py F           [100%]
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:69: in test_another_agents_run_of_the_same_id_is_not_read
E   AssertionError: assert WaitResult(st...}, error=None) == WaitResult(st...}, error=None)
E     
E     Omitting 1 identical items, use -vv to show
E     Differing attributes:
E     ['status', 'outputs']
E     
E     Drill down into differing attribute status:
E       status: 'pending' != 'done'...
FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_another_agents_run_of_the_same_id_is_not_read
```

## Green

After `plan_waits.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Another agent's run of the same id is not read.
- **Real path.** The real plan waits (`agents/plan_waits.py`) over the suite's moto agents table; nothing of the read mocked.
- **Not a tautology.** The expected result (`done`, from the named agent's `completed` row) is the test's literal.
- **Fails on the break.** With the break (an agent-run wait reads the run under a `JOB#` sort key, not `RUN#`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/164 on voc-lead's carry of voc-mp-e's 3387716d0 as 7.252.00 (tree 939c72e4, at 7ee7d0a6f), the first record of this test: the Break, Red and Green above are this run's.
