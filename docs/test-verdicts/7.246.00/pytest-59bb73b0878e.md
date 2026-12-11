---
item: 7.246.00
test: voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_the_run_id_must_be_a_run_agent_steps_output
digest: 08af7564b0e9318638246b2673341e2d7a2af0ed6b2a6b88f865b568d07a3cce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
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

A plan can wait for an agent run it started: a run_agent step, then an agent_run wait on its run (the agent its run step runs, the run_id that step output, after it), checked alike in Python and TypeScript; the wait ends when the run completes, fails when it fails, is cancelled or a person stopped it, stays pending while it runs or waits for a person, and times out naming the run; a workspace plan's agent-run wait fails without a read; each agent run a plan started counts toward its jobs cap; the plan card labels the wait in every language.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_the_run_id_must_be_a_run_agent_steps_output
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

An agent_run wait may wait for any step's run_id, not only a run_agent step's.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -460,7 +460,7 @@
     match = _REFERENCE_RE.fullmatch(str(wait.get('run_id')))
     run = by_id.get(match.group(1)) if match is not None and match.group(2) == 'run_id' else None
     if run is None or run['id'] not in ancestors.get(step['id'], set()) or run['kind'] != 'write' \
-            or run['write']['tool'] != 'run_agent':
+            or False:
         return [_error(_RUN_ID_MESSAGE, step['id'], 'wait.run_id')]
     agent = run['write']['args'].get('agent_id')
     if wait.get('agent_id') == agent:
```

## Red

```
_______________ test_the_run_id_must_be_a_run_agent_steps_output _______________
<scratch>/voc-datalake/lambda/shared/test/test_plan_wait_rules.py:34: in test_the_run_id_must_be_a_run_agent_steps_output
    assert _errors(_fixture('invalid-agent-run-wait-not-a-run')) == expected
E   AssertionError: assert [{'message': ...it.agent_id'}] == [{'step': 's2... runs after'}]
E     
E     At index 0 diff: {'message': 'an agent_run wait must name the agent step s1 runs ()', 'step': 's2', 'field': 'wait.agent_id'} != {'step': 's2', 'field': 'wait.run_id', 'message': 'an agent_run wait must wait for the run_id of a run_agent step this one runs after'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_the_run_id_must_be_a_run_agent_steps_output
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_the_run_id_must_be_a_run_agent_steps_output
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **Tests the item.** The run id must be a run agent steps output.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected outcomes, errors and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an agent_run wait may wait for any step's run_id, not only a run_agent step's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/157 on voc-lead's carry of voc-mp-e's 13d33b19c as 7.246.00 (tree de2394c9, at 033be5937), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/159 on voc-lead's carry (tree c568332a, at 4f8698fd3): the jscpd fix moved the file's shared helpers into the plan rule kit (shared/test/plan_rule_kit.py, plan/rule-test-kit.ts), which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.246.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
