---
item: 7.617.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_the_workspaces_plans_are_exported_with_their_steps_and_journal_and_the_listed_fields_only
digest: 012259b7611f8cbfeacd72a6501a0b9cbef80af78686e8269f8cb3d21c2a28de
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_the_workspaces_plans_are_exported_with_their_steps_and_journal_and_the_listed_fields_only
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W6b applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The export leaves out the approved plan itself (`plan_json`). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/plans.py
+++ b/voc-datalake/lambda/jobs/workspace_export/plans.py
@@ -44,1 +44,1 @@
-    'pk', 'sk', 'plan_id', 'status', 'goal', 'plan_json', 'fingerprint', 'approver_sub', 'conversation_id',
+    'pk', 'sk', 'plan_id', 'status', 'goal', 'fingerprint', 'approver_sub', 'conversation_id',
```

## Red

```
_ test_the_workspaces_plans_are_exported_with_their_steps_and_journal_and_the_listed_fields_only _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py:87: in test_the_workspaces_plans_are_exported_with_their_steps_and_journal_and_the_listed_fields_only
    assert ps.stored_plan(meta) == fixture_plan()
E   AssertionError: assert {} == {'schema': 'v...['s1'], ...}]}
E     
E     Right contains 3 more items:
E     {'goal': 'Create a checkout project and derive personas',
E      'schema': 'voc-plan/1',
E      'steps': [{'id': 's1',
E                 'kind': 'write',
E                 'pack': 'core',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_the_workspaces_plans_are_exported_with_their_steps_and_journal_and_the_listed_fields_only
============================== 1 failed in 1.07s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_plans.py::test_the_workspaces_plans_are_exported_with_their_steps_and_journal_and_the_listed_fields_only
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.08s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the export leaves out the approved plan itself (`plan_json`)).
- **real_path**: it drives the product's own code (plans.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
