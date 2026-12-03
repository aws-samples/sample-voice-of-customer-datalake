---
item: 7.246.00
test: voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_a_run_step_naming_no_agent_is_reported_the_same_way_as_in_typescript
digest: 1c198faedf91e42416b10cac767745e6d435290891c825b4134fe23994baa960
verdict: ACCEPT
evaluator: voc-eval/157
author: voc-mp-e/author
sha: 033be5937
tree: de2394c9448c1b662943976a0dcc5a92b72b6dd6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_a_run_step_naming_no_agent_is_reported_the_same_way_as_in_typescript
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033be5937, the carry's base.

## Break

A run step naming no agent reports `None`, not an empty name.

```diff
diff --git a/voc-datalake/lambda/shared/plan_schema.py b/voc-datalake/lambda/shared/plan_schema.py
--- a/voc-datalake/lambda/shared/plan_schema.py
+++ b/voc-datalake/lambda/shared/plan_schema.py
@@ -370,7 +370,7 @@
     agent = run['write']['args'].get('agent_id')
     if wait.get('agent_id') == agent:
         return []
-    named = agent if isinstance(agent, str) else ''
+    named = str(agent)
     return [_error(f"an agent_run wait must name the agent step {run['id']} runs ({named})", step['id'],
                    'wait.agent_id')]
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_wait_rules.py F                [100%]
voc-datalake/lambda/shared/test/test_plan_wait_rules.py:65: in test_a_run_step_naming_no_agent_is_reported_the_same_way_as_in_typescript
E   AssertionError: assert [{'message': ...it.agent_id'}] == [{'step': 's2... s1 runs ()'}]
E     
E     At index 0 diff: {'message': 'an agent_run wait must name the agent step s1 runs (None)', 'step': 's2', 'field': 'wait.agent_id'} != {'step': 's2', 'field': 'wait.agent_id', 'message': 'an agent_run wait must name the agent step s1 runs ()'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_plan_wait_rules.py::test_a_run_step_naming_no_agent_is_reported_the_same_way_as_in_typescript
========================= 1 failed, 1 warning in 0.62s =========================
```

## Green

After `plan_schema.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_wait_rules.py .                [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_wait_rules.py .                [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_plan_wait_rules.py .                [100%]
========================= 1 passed, 1 warning in 1.06s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run step naming no agent is reported the same way as in typescript.
- **Real path.** The real plan schema rules (`shared/plan_schema.py`, `plan/wait-rules.ts`), the plan waits and the conductor's state over the suite's moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected outcomes, errors and counts are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a run step naming no agent reports `None`, not an empty name), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/157 on voc-lead's carry of voc-mp-e's 13d33b19c as 7.246.00 (tree de2394c9, at 033be5937), the first record of this test: the Break, Red and Green above are this run's.
