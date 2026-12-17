---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10]
digest: e78273b4d6a556931110fdc1dda434cf412f5b7df2cd747dd27161deb84489a2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
@@ -130,1 +130,1 @@
-    plans = [((at, int(match['number']), int(match['attempt']), int(match['plan'])), key)
+    plans = [((at, key), key)  # voc-eval2 break
```

## Red

```
_ test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:313: in test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name
    assert 'The later agent.' in w.session.tools.call('read_plan', {}).text
E   assert 'The later agent.' in '<<<DATA plan:hunter-9 117f8ff59b9f5812>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A duration label s..."role": "builder",\n   "title": "Hours in a duration label"\n  }\n ]\n}\n<<<END DATA plan:hunter-9 117f8ff59b9f5812>>>'
E    +  where '<<<DATA plan:hunter-9 117f8ff59b9f5812>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A duration label s..."role": "builder",\n   "title": "Hours in a duration label"\n  }\n ]\n}\n<<<END DATA plan:hunter-9 117f8ff59b9f5812>>>' = ToolResult(text='<<<DATA plan:hunter-9 117f8ff59b9f5812>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A ...n  }\n ]\n}\n<<<END DATA plan:hunter-9 117f8ff59b9f5812>>>', error=False, finished=None, checkpoint=None, paused=False).text
E    +    where ToolResult(text='<<<DATA plan:hunter-9 117f8ff59b9f5812>>>\n{\n "requirements": [\n  {\n   "id": "R1",\n   "text": "A ...n  }\n ]\n}\n<<<END DATA plan:hunter-9 117f8ff59b9f5812>>>', error=False, finished=None, checkpoint=None, paused=False) = call('read_plan', {})
E    +      where call = <engineering.runtime.harness.tools.ToolBox object at 0xefa3628a2ad0>.call
E    +        where <engineering.runtime.harness.tools.ToolBox object at 0xefa3628a2ad0> = AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='pla...d_for='', handed=[], seen_since_save=[], heard=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None).tools
E    +          where AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='pla...d_for='', handed=[], seen_since_save=[], heard=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None) = World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task..._planners_plans_in_one0/repo', home='/mnt/nvme/quick/pytest-of-quick/pytest-2861/test_two_planners_plans_in_one0/home').session
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10]
============================== 1 failed in 0.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_two_planners_plans_in_one_second_read_the_later_agents_never_by_its_name[hunter-9-hunter-10]
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.74s ===============================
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
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
