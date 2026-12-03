---
item: 7.246.00
test: voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_run_waiting_for_a_person_times_the_wait_out_naming_the_run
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

A plan can wait for an agent run it started: a run_agent step, then an agent_run wait on its run (the agent its run step runs, the run_id that step output, after it), checked alike in Python and TypeScript; the wait ends when the run completes, fails when it fails, is cancelled or a person stopped it, stays pending while it runs or waits for a person, and times out naming the run; a workspace plan's agent-run wait fails without a read; each agent run a plan started counts toward its jobs cap; the plan card labels the wait in every language.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_run_waiting_for_a_person_times_the_wait_out_naming_the_run
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

A timed-out agent-run wait does not name the run.

```diff
diff --git a/voc-datalake/lambda/agents/plan_waits.py b/voc-datalake/lambda/agents/plan_waits.py
--- a/voc-datalake/lambda/agents/plan_waits.py
+++ b/voc-datalake/lambda/agents/plan_waits.py
@@ -189,7 +189,7 @@
         run = resolve_value(wait.get('run_id'), resolved)
     except UnresolvedReference:
         run = None
-    named = f' {run}' if isinstance(run, str) and run else ''
+    named = ''
     return f'The agent run{named} did not finish within {timeout_minutes(wait)} minutes.'
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py F           [100%]
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py:129: in test_a_run_waiting_for_a_person_times_the_wait_out_naming_the_run
E   AssertionError: assert 'The agent ru...in 5 minutes.' == 'The agent ru...in 5 minutes.'
E     
E     - The agent run s1-run_id did not finish within 5 minutes.
E     ?               ----------
E     + The agent run did not finish within 5 minutes.
FAILED voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py::test_a_run_waiting_for_a_person_times_the_wait_out_naming_the_run
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `plan_waits.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_waits_agent_run.py .           [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run waiting for a person times the wait out naming the run.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected outcomes, errors and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a timed-out agent-run wait does not name the run), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/157 on voc-lead's carry of voc-mp-e's 13d33b19c as 7.246.00 (tree de2394c9, at 033be5937), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/164 on voc-lead's carry of 7.252.00 (tree 939c72e4, at 7ee7d0a6f): the release reshapes tests in this file (3387716d0: the cross-agent wait test, the choice refusals' status asserted before their error), which moved its digest. The Break, Red and Green above are this run's.
