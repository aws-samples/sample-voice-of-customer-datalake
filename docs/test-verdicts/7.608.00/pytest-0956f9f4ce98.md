---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10]
digest: 25cc54cef6d36a815974c964acb245bbbf31ae3c371e2e1faf253391a5f8889d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 76ca25ebf
tree: 5ad220717216015f53c0fec8b9a1dbf905f49350
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan's part B, the plan check (train 61; voc-lead's 17:49: option P, the plan as a record, at most two returns to the planner, then a person).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.608.00's landing fixes, 76ca25ebf (tree 5ad22071), the gate's own pinned command. The author's tree was not edited.

## Break

A same-second tie breaks on the key as text (role name, then the number's digits), not the agent's number. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -114,1 +114,1 @@
-    plans = [((at, int(match['number']), int(match['attempt']), int(match['plan'])), key)
+    plans = [((at, key), key)  # voc-eval2 break
```

## Red

```
_ test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:296: in test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name
    assert 'The later agent.' in w.session.tools.call('read_plan', {}).text
E   assert 'The later agent.' in '<<<DATA plan:hunter-9 1f38d779ce545944>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A duration label s..."role": "builder",\n   "title": "Hours in a duration label"\n  }\n ]\n}\n<<<END DATA plan:hunter-9 1f38d779ce545944>>>'
E    +  where '<<<DATA plan:hunter-9 1f38d779ce545944>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A duration label s..."role": "builder",\n   "title": "Hours in a duration label"\n  }\n ]\n}\n<<<END DATA plan:hunter-9 1f38d779ce545944>>>' = ToolResult(text='<<<DATA plan:hunter-9 1f38d779ce545944>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A ...n  }\n ]\n}\n<<<END DATA plan:hunter-9 1f38d779ce545944>>>', error=False, finished=None, checkpoint=None, paused=False).text
E    +    where ToolResult(text='<<<DATA plan:hunter-9 1f38d779ce545944>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A ...n  }\n ]\n}\n<<<END DATA plan:hunter-9 1f38d779ce545944>>>', error=False, finished=None, checkpoint=None, paused=False) = call('read_plan', {})
E    +      where call = <engineering.runtime.harness.tools.ToolBox object at 0xe1e1dc237390>.call
E    +        where <engineering.runtime.harness.tools.ToolBox object at 0xe1e1dc237390> = AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='pla...d_for='', handed=[], seen_since_save=[], heard=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None).tools
E    +          where AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='pla...d_for='', handed=[], seen_since_save=[], heard=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None) = World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task..._planners_plans_in_one0/repo', home='/mnt/nvme/quick/pytest-of-quick/pytest-1164/test_two_planners_plans_in_one0/home').session
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10]
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10]
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.608.00's plan-tools landing fix's rules, the one the break above breaks (a same-second tie breaks on the key as text (role name, then the number's digits), not the agent's number).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: Case hunter-9/hunter-10: 'hunter-9/' > 'hunter-10/' as text, so the earlier agent's plan is read: fails at assert 'The later agent.' in ... (case 2, hunter-1 > coordinator-2 by name, fails too).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
