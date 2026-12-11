---
item: 7.246.00
test: voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_an_agent_created_by_the_plan_is_named_by_the_same_reference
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_an_agent_created_by_the_plan_is_named_by_the_same_reference
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

An agent_run wait may name any agent, not the one its run step runs.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -463,8 +463,7 @@
             or run['write']['tool'] != 'run_agent':
         return [_error(_RUN_ID_MESSAGE, step['id'], 'wait.run_id')]
     agent = run['write']['args'].get('agent_id')
-    if wait.get('agent_id') == agent:
-        return []
+    return []
     named = agent if isinstance(agent, str) else ''
     return [_error(f"an agent_run wait must name the agent step {run['id']} runs ({named})", step['id'],
                    'wait.agent_id')]
```

## Red

```
_______ test_an_agent_created_by_the_plan_is_named_by_the_same_reference _______
<scratch>/voc-datalake/lambda/shared/test/test_plan_wait_rules.py:47: in test_an_agent_created_by_the_plan_is_named_by_the_same_reference
    assert [error['field'] for error in _errors({**plan, 'steps': [create, run, wait]})] == ['wait.agent_id']
E   AssertionError: assert [] == ['wait.agent_id']
E     
E     Right contains one more item: 'wait.agent_id'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_an_agent_created_by_the_plan_is_named_by_the_same_reference
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_an_agent_created_by_the_plan_is_named_by_the_same_reference
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **Tests the item.** An agent created by the plan is named by the same reference.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected outcomes, errors and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an agent_run wait may name any agent, not the one its run step runs), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/157 on voc-lead's carry of voc-mp-e's 13d33b19c as 7.246.00 (tree de2394c9, at 033be5937), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/159 on voc-lead's carry (tree c568332a, at 4f8698fd3): the jscpd fix moved the file's shared helpers into the plan rule kit (shared/test/plan_rule_kit.py, plan/rule-test-kit.ts), which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.246.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
