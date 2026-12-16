---
item: 7.608.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_final_go_never_reads_the_plan_reviewers_findings_about_a_plan
digest: 694bacc1af9c2d8d30013c898d762c899bd87f848c6dcef868c741888c9d75c2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 5115aaa68
tree: 434fb577fee33b55284e33da1327ae269c78df43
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_final_go_never_reads_the_plan_reviewers_findings_about_a_plan
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

read_findings takes a plan reviewer's findings shards too, so the final go reads the findings about a plan. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -52,1 +52,1 @@
-                               r'pr-reviewer)-[0-9]{1,3})/commits/(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})/[^_/][^/]*/'
+                               r'pr-reviewer|plan-reviewer)-[0-9]{1,3})/commits/(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})/[^_/][^/]*/'  # voc-eval2 break
```

## Red

```
____ test_the_final_go_never_reads_the_plan_reviewers_findings_about_a_plan ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py:151: in test_the_final_go_never_reads_the_plan_reviewers_findings_about_a_plan
    assert 'Minutes have no task' not in read.text
E   assert 'Minutes have no task' not in '<<<DATA fin...41f197178>>>'
E     
E     'Minutes have no task' is contained here:
E       "title": "Minutes have no task"}]
E       <<<END DATA findings 239eb8741f197178>>>
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_final_go_never_reads_the_plan_reviewers_findings_about_a_plan
============================== 1 failed in 0.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_plan_tools.py::test_the_final_go_never_reads_the_plan_reviewers_findings_about_a_plan
============================== 1 passed in 0.16s ===============================
```

```
============================== 1 passed in 0.15s ===============================
```

```
============================== 1 passed in 0.15s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (read_findings takes a plan reviewer's findings shards too, so the final go reads the findings about a plan).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert 'Minutes have no task' not in read.text fails (in the test function).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 434fb577 at 5115aaa68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
