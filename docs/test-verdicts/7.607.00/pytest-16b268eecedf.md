---
item: 7.607.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_each_role_runs_the_plans_model_at_the_plans_effort
digest: f6352f5e48870b3560ed1a4748e5119496295618572943b2748c6f3f9758745e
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

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_each_role_runs_the_plans_model_at_the_plans_effort
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The compiled role record drops the card's effort, so the Opus roles run at medium instead of the plan's high. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/orchestration/compile.py
+++ b/voc-datalake/lambda/engineering/orchestration/compile.py
@@ -157,1 +157,1 @@
-                 effort=card['model'].get('effort'))
+                 effort=None)  # voc-eval2 break
```

## Red

```
___________ test_each_role_runs_the_plans_model_at_the_plans_effort ____________
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py:50: in test_each_role_runs_the_plans_model_at_the_plans_effort
    assert {role: (record['model'], claude_effort(record['model'], record.get('effort')))
E   AssertionError: assert {'mapper': ('... 'high'), ...} == {'understande... 'high'), ...}
E     
E     Omitting 7 identical items, use -vv to show
E     Differing items:
E     {'pr-reviewer': ('global.anthropic.claude-opus-5-5', 'medium')} != {'pr-reviewer': ('global.anthropic.claude-opus-5-5', 'high')}
E     {'commit-reviewer': ('global.anthropic.claude-opus-5-5', 'medium')} != {'commit-reviewer': ('global.anthropic.claude-opus-5-5', 'high')}
E     {'hunter': ('global.anthropic.claude-opus-5-5', 'medium')} != {'hunter': ('global.anthropic.claude-opus-5-5', 'high')}
E     {'coordinator': ('global.anthropic.claude-opus-5-5', 'medium')} != {'coordinator': ('global.anthropic.claude-opus-5-5', 'high')}...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_each_role_runs_the_plans_model_at_the_plans_effort
============================== 1 failed in 1.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_card_effort.py::test_each_role_runs_the_plans_model_at_the_plans_effort
============================== 1 passed in 1.53s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the compiled role record drops the card's effort, so the Opus roles run at medium instead of the plan's high).
- **real_path**: it drives the product's own code (compile.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The test's own assert {...} == PLAN fails (coordinator, hunter, the reviewers and final-go at medium).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
