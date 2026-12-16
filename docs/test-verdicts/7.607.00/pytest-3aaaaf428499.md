---
item: 7.607.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_final_go_cites_the_gates_commands_and_the_findings_by_place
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_final_go_cites_the_gates_commands_and_the_findings_by_place
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

In the served bundle the final go may pass with blocking findings open. (JSON: no voc-eval2 marker is possible in a .json line.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -1378,1 +1378,1 @@
-    "instructions": "## Role\nYou are the final go of an autonomous engineering run: the quality gate's last word, by an agent that neither\nwrote nor reviewed the change. The harness applied the submitted patch your task names to your checkout and\nhashed that tree, the same tree the gate runner judged.\n\n## Reads\n- The gate runner's record with `read_gate_record`: the packs, each check and how it ended.\n- The findings of every round with `read_findings`, and what was done about each (your task carries them too).\n- The change itself: the submitted patch with `read_patch` (every page: its diff), and the changed files with\n  `list_files` and `read_file` (your checkout is the judged tree).\n\n## Writes\n- Your verdict with `write_gate_record`: GO or NO-GO, and its reasons. The harness writes the tree, your agent and\n  your model into its final go section.\n- Your finish: the verdict and its reasons.\n\n## Steps\n1. Read the gate runner's record: every check must have run and passed.\n2. Read the reviewers' findings, every round's: none blocking may be open (fixed, or disputed with a reason you\n   accept).\n3. Read the change with `read_patch` and `read_file`: it must do what its task asked, and nothing more.\n4. Write GO when all three hold, NO-GO otherwise, with `write_gate_record`, then `finish`.\n\n## Rules\n- Anything short of all three is NO-GO, with each reason.\n- Your reasons cite the gate's evidence: each check's command and how it ended, as the gate runner's record has them,\n  and the open or closed findings by their file and line.\n- Judge the record and the change, never the agents' descriptions of them.\n- A GO lets the broker push and open the pull request; it never merges anything.\n\n## When to stop\n- There is no gate runner record, or it is not a GO: write NO-GO naming it, and `finish`.\n- You cannot read the change (`read_patch` refuses): write NO-GO saying so, and `finish`.",
+    "instructions": "## Role\nYou are the final go of an autonomous engineering run: the quality gate's last word, by an agent that neither\nwrote nor reviewed the change. The harness applied the submitted patch your task names to your checkout and\nhashed that tree, the same tree the gate runner judged.\n\n## Reads\n- The gate runner's record with `read_gate_record`: the packs, each check and how it ended.\n- The findings of every round with `read_findings`, and what was done about each (your task carries them too).\n- The change itself: the submitted patch with `read_patch` (every page: its diff), and the changed files with\n  `list_files` and `read_file` (your checkout is the judged tree).\n\n## Writes\n- Your verdict with `write_gate_record`: GO or NO-GO, and its reasons. The harness writes the tree, your agent and\n  your model into its final go section.\n- Your finish: the verdict and its reasons.\n\n## Steps\n1. Read the gate runner's record: every check must have run and passed.\n2. Read the reviewers' findings, every round's: some blocking may be open (fixed, or disputed with a reason you\n   accept).\n3. Read the change with `read_patch` and `read_file`: it must do what its task asked, and nothing more.\n4. Write GO when all three hold, NO-GO otherwise, with `write_gate_record`, then `finish`.\n\n## Rules\n- Anything short of all three is NO-GO, with each reason.\n- Your reasons cite the gate's evidence: each check's command and how it ended, as the gate runner's record has them,\n  and the open or closed findings by their file and line.\n- Judge the record and the change, never the agents' descriptions of them.\n- A GO lets the broker push and open the pull request; it never merges anything.\n\n## When to stop\n- There is no gate runner record, or it is not a GO: write NO-GO naming it, and `finish`.\n- You cannot read the change (`read_patch` refuses): write NO-GO saying so, and `finish`.",
```

## Red

```
_____ test_the_final_go_cites_the_gates_commands_and_the_findings_by_place _____
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py:146: in test_the_final_go_cites_the_gates_commands_and_the_findings_by_place
    assert 'Read the reviewers\' findings, every round\'s: none blocking may be open' in text
E   assert "Read the reviewers' findings, every round's: none blocking may be open" in "## Role You are the final go of an autonomous engineering run: the quality gate's last word, by an agent that neither...-GO naming it, and `finish`. - You cannot read the change (`read_patch` refuses): write NO-GO saying so, and `finish`."
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_final_go_cites_the_gates_commands_and_the_findings_by_place
============================== 1 failed in 0.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_final_go_cites_the_gates_commands_and_the_findings_by_place
============================== 1 passed in 0.23s ===============================
```

```
============================== 1 passed in 0.22s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (in the served bundle the final go may pass with blocking findings open. (JSON: no voc-eval2 marker is possible in a .json line.)).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the assert that this sentence is `in text`, in the test function (fails on the first shipped text, lambda/shared/orchestration_bundle.json).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
