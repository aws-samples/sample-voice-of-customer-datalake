---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_plan_a_crashed_session_left_unrecorded_pushes_the_next_number_on
digest: d3e98bde919102fd8a7e68c939969525a788478f3dde4fd7a8fd6e548806d770
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_plan_a_crashed_session_left_unrecorded_pushes_the_next_number_on
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

write_plan no longer counts the plans already under its prefix, so after a crashed session's unrecorded plan-001 it writes plan-001 again instead of plan-002. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/plan_tools.py
@@ -255,1 +255,1 @@
-        written = len(_listed(context, prefix))   # (its own attempt's plans alone)
+        written = 0  # voc-eval2 break
```

## Red

```
___ test_a_plan_a_crashed_session_left_unrecorded_pushes_the_next_number_on ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:359: in test_a_plan_a_crashed_session_left_unrecorded_pushes_the_next_number_on
    assert f'{prefix}plan-002.json' in w.store.objects
E   assert 'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/_plan/attempt-1/plan-002.json' in {'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/_plan/attempt-1/...shows \\"2 h\\".", "out_of_bounds": "The minutes format.", "role": "builder", "title": "Hours in a duration label"}]}'}
E    +  where {'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/_plan/attempt-1/...shows \\"2 h\\".", "out_of_bounds": "The minutes format.", "role": "builder", "title": "Hours in a duration label"}]}'} = FakeStore(objects={'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/ccccccccccccccccccccccccccccccccccccccc...".", "out_of_bounds": "The minutes format.", "role": "builder", "title": "Hours in a duration label"}]}'}, prefixes=[]).objects
E    +    where FakeStore(objects={'ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/ccccccccccccccccccccccccccccccccccccccc...".", "out_of_bounds": "The minutes format.", "role": "builder", "title": "Hours in a duration label"}]}'}, prefixes=[]) = World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...an_a_crashed_session_0/repo', home='<tmp>/test_a_plan_a_crashed_session_0/home').store
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_plan_a_crashed_session_left_unrecorded_pushes_the_next_number_on
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_a_plan_a_crashed_session_left_unrecorded_pushes_the_next_number_on
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (write_plan no longer counts the plans already under its prefix, so after a crashed session's unrecorded plan-001 it writes plan-001 again instead of plan-002).
- **real_path**: it drives the product's own code (plan_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert f'{prefix}plan-002.json' in w.store.objects fails (in the test function; the fake store overwrites plan-001).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
