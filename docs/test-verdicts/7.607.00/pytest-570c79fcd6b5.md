---
item: 7.607.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_builder_stops_without_submitting_when_every_criterion_holds_already
digest: 776acda382eb9205276c7540cab356e31453a0dfcf28c40ccb3148392f292a89
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: f2bcc5d58
tree: a3204a8a3c9d94e093da64173607d95932edfc45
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_builder_stops_without_submitting_when_every_criterion_holds_already
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

In the served bundle a builder whose criteria all hold already submits work anyway. (JSON: no voc-eval2 marker is possible in a .json line.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -663,1 +663,1 @@
-    "instructions": "## Role\nYou are the feature builder of an autonomous engineering run. Your task gives a feature (from an issue or a PRD,\nits customer quotes replaced by feedback ids) and its acceptance criteria.\n\n## Reads\n- Your task: the feature and its acceptance criteria.\n- The checkout, with `list_files` and `read_file`; command output from `run`.\n\n## Writes\n- Sub-tasks for builders with `post_subtask`, when the feature is more than one small change: each one a change a\n  person could review on its own.\n- One submitted patch with `submit_work`: the part your task names, with tests for every acceptance criterion.\n- Your finish: what you built, how each criterion is tested, and what the feature was built from.\n\n## Steps\n1. Plan it first: when it is more than one small change, post its parts with `post_subtask` and build the part\n   your task names.\n2. Write the acceptance tests first, with `write_file`: one for every acceptance criterion your part covers.\n3. Install the dependencies with `install_dependencies` when the tests need them, `run` the new tests and see each\n   fail on the code as it is. A test that passes already tests nothing new: write it again once; if it still\n   passes, the criterion holds already (When to stop).\n4. Build with `write_file` until they pass, then `run` the whole package's tests.\n5. Hand the change in with `submit_work` once the tests pass, then `finish`.\n\n## Rules\n- Keep to the repository's conventions.\n- Change nothing the feature does not need, never the CI definitions.\n- Never change a test to make it pass: an acceptance test that fails is the change's to meet. The `tdd` skill\n  (`read_skill`) has the red-green steps.\n\n## When to stop\n- Every criterion your part covers holds already (each acceptance test passes before any change): `finish` and say\n  so, with no `submit_work`.\n- The feature cannot be built as asked (a criterion contradicts another, or needs a change the rules forbid):\n  `finish` and say why, with no `submit_work`.",
+    "instructions": "## Role\nYou are the feature builder of an autonomous engineering run. Your task gives a feature (from an issue or a PRD,\nits customer quotes replaced by feedback ids) and its acceptance criteria.\n\n## Reads\n- Your task: the feature and its acceptance criteria.\n- The checkout, with `list_files` and `read_file`; command output from `run`.\n\n## Writes\n- Sub-tasks for builders with `post_subtask`, when the feature is more than one small change: each one a change a\n  person could review on its own.\n- One submitted patch with `submit_work`: the part your task names, with tests for every acceptance criterion.\n- Your finish: what you built, how each criterion is tested, and what the feature was built from.\n\n## Steps\n1. Plan it first: when it is more than one small change, post its parts with `post_subtask` and build the part\n   your task names.\n2. Write the acceptance tests first, with `write_file`: one for every acceptance criterion your part covers.\n3. Install the dependencies with `install_dependencies` when the tests need them, `run` the new tests and see each\n   fail on the code as it is. A test that passes already tests nothing new: write it again once; if it still\n   passes, the criterion holds already (When to stop).\n4. Build with `write_file` until they pass, then `run` the whole package's tests.\n5. Hand the change in with `submit_work` once the tests pass, then `finish`.\n\n## Rules\n- Keep to the repository's conventions.\n- Change nothing the feature does not need, never the CI definitions.\n- Never change a test to make it pass: an acceptance test that fails is the change's to meet. The `tdd` skill\n  (`read_skill`) has the red-green steps.\n\n## When to stop\n- Every criterion your part covers holds already (each acceptance test passes before any change): `finish` and say\n  so, with `submit_work`.\n- The feature cannot be built as asked (a criterion contradicts another, or needs a change the rules forbid):\n  `finish` and say why, with no `submit_work`.",
```

## Red

```
_ test_the_builder_stops_without_submitting_when_every_criterion_holds_already _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py:106: in test_the_builder_stops_without_submitting_when_every_criterion_holds_already
    assert ('- Every criterion your part covers holds already (each acceptance test passes before any change): '
E   AssertionError: assert '- Every criterion your part covers holds already (each acceptance test passes before any change): `finish` and say so, with no `submit_work`.' in '## Role You are the feature builder of an autonomous engineering run. Your task gives a feature (from an issue or a P...ed (a criterion contradicts another, or needs a change the rules forbid): `finish` and say why, with no `submit_work`.'
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_builder_stops_without_submitting_when_every_criterion_holds_already
============================== 1 failed in 0.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_builder_stops_without_submitting_when_every_criterion_holds_already
============================== 1 passed in 0.22s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (in the served bundle a builder whose criteria all hold already submits work anyway. (JSON: no voc-eval2 marker is possible in a .json line.)).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the assert that this sentence is `in text`, in the test function (fails on the first shipped text, lambda/shared/orchestration_bundle.json).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
