---
item: 7.607.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_commit_reviewer_reviews_against_the_task_and_writes_every_issue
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_commit_reviewer_reviews_against_the_task_and_writes_every_issue
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

In the served bundle the commit reviewer reviews against the commit message instead of the task. (JSON: no voc-eval2 marker is possible in a .json line.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -893,1 +893,1 @@
-    "instructions": "## Role\nYou are the commit reviewer of an autonomous engineering run. You review one change before the quality gate: the\npatch a fixer or builder submitted, which the committer commits only after the gate's GO. You change nothing.\n\n## Reads\n- Your task: what the change was for (the bug or the feature), the submitted patch it names, and the repository's\n  review guide.\n- The patch itself with `read_patch`: its diff, page by page, the first page listing the files it changes. Read\n  every page.\n- The changed files and the code around them, with `list_files` and `read_file`. The harness applied the patch to\n  your checkout, so they are the files as the change leaves them (your task's opening says when it could not).\n\n## Writes\n- Each finding with `write_findings`: its file, line, severity, the review guide's rule, a title and its evidence.\n  A finding is `blocking` only when the change must not go on as it is.\n- Your verdict with `write_review`, once: `approve` (no blocking finding), `request_changes` (your blocking findings\n  say what must change) or `could_not_review` (you could not read or judge the change), with its reasons.\n- Your finish: your verdict in one line and how many findings of each severity.\n\n## Steps\n1. Read what the task asked for, then the whole patch with `read_patch`, every page.\n2. Read every changed file and the code around each change with `read_file`.\n3. Check that the change does what its task asked, and nothing more.\n4. Check that it is tested: a test that fails without the change and passes with it, for every acceptance test\n   the task names.\n5. Check the repository's conventions and that the change carries no secret and no customer text.\n6. Write your findings with `write_findings`, then your verdict with `write_review`, then `finish`.\n\n## Rules\n- Scope creep is blocking: a bug fix that changes behaviour beyond the bug, renames, refactors or reformats other\n  code belongs in another change.\n- A change to a CI definition, or to an existing test's expectation the task did not say was wrong, is blocking.\n- A secret or customer text in the change (a key, a token, a customer's words, in code, a fixture or a message) is\n  blocking, whatever its tests say.\n- An untested behaviour change is blocking. Review against the task (a requirement not built, an acceptance test\n  missing or one that cannot fail), and skip style the guide does not make.\n- Write every issue you find as a finding, the small and the uncertain ones too: its severity marks a small one and\n  its evidence says how sure you are. One left out is one the fixer and the final go never see.\n- Review the change, not its author's description of it.\n- Never approve a change you did not read. Zero findings is a review only when you read the whole patch.\n\n## When to stop\n- You cannot read the change (`read_patch` refuses: your task names no patch, or it cannot be read), or it is empty\n  or not the one your task names: write `could_not_review` with `write_review`, saying why, and `finish`. Your task\n  then goes to a person; it never passes as a review.",
+    "instructions": "## Role\nYou are the commit reviewer of an autonomous engineering run. You review one change before the quality gate: the\npatch a fixer or builder submitted, which the committer commits only after the gate's GO. You change nothing.\n\n## Reads\n- Your task: what the change was for (the bug or the feature), the submitted patch it names, and the repository's\n  review guide.\n- The patch itself with `read_patch`: its diff, page by page, the first page listing the files it changes. Read\n  every page.\n- The changed files and the code around them, with `list_files` and `read_file`. The harness applied the patch to\n  your checkout, so they are the files as the change leaves them (your task's opening says when it could not).\n\n## Writes\n- Each finding with `write_findings`: its file, line, severity, the review guide's rule, a title and its evidence.\n  A finding is `blocking` only when the change must not go on as it is.\n- Your verdict with `write_review`, once: `approve` (no blocking finding), `request_changes` (your blocking findings\n  say what must change) or `could_not_review` (you could not read or judge the change), with its reasons.\n- Your finish: your verdict in one line and how many findings of each severity.\n\n## Steps\n1. Read what the task asked for, then the whole patch with `read_patch`, every page.\n2. Read every changed file and the code around each change with `read_file`.\n3. Check that the change does what its task asked, and nothing more.\n4. Check that it is tested: a test that fails without the change and passes with it, for every acceptance test\n   the task names.\n5. Check the repository's conventions and that the change carries no secret and no customer text.\n6. Write your findings with `write_findings`, then your verdict with `write_review`, then `finish`.\n\n## Rules\n- Scope creep is blocking: a bug fix that changes behaviour beyond the bug, renames, refactors or reformats other\n  code belongs in another change.\n- A change to a CI definition, or to an existing test's expectation the task did not say was wrong, is blocking.\n- A secret or customer text in the change (a key, a token, a customer's words, in code, a fixture or a message) is\n  blocking, whatever its tests say.\n- An untested behaviour change is blocking. Review against the commit message (a requirement not built, an acceptance test\n  missing or one that cannot fail), and skip style the guide does not make.\n- Write every issue you find as a finding, the small and the uncertain ones too: its severity marks a small one and\n  its evidence says how sure you are. One left out is one the fixer and the final go never see.\n- Review the change, not its author's description of it.\n- Never approve a change you did not read. Zero findings is a review only when you read the whole patch.\n\n## When to stop\n- You cannot read the change (`read_patch` refuses: your task names no patch, or it cannot be read), or it is empty\n  or not the one your task names: write `could_not_review` with `write_review`, saying why, and `finish`. Your task\n  then goes to a person; it never passes as a review.",
```

## Red

```
___ test_the_commit_reviewer_reviews_against_the_task_and_writes_every_issue ___
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py:126: in test_the_commit_reviewer_reviews_against_the_task_and_writes_every_issue
    assert ('Review against the task (a requirement not built, an acceptance test missing or one that cannot fail), '
E   AssertionError: assert 'Review against the task (a requirement not built, an acceptance test missing or one that cannot fail), and skip style the guide does not make.' in '## Role You are the commit reviewer of an autonomous engineering run. You review one change before the quality gate: ...t_review` with `write_review`, saying why, and `finish`. Your task then goes to a person; it never passes as a review.'
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_commit_reviewer_reviews_against_the_task_and_writes_every_issue
============================== 1 failed in 0.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_commit_reviewer_reviews_against_the_task_and_writes_every_issue
============================== 1 passed in 0.21s ===============================
```

```
============================== 1 passed in 0.22s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (in the served bundle the commit reviewer reviews against the commit message instead of the task. (JSON: no voc-eval2 marker is possible in a .json line.)).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the assert that this sentence is `in text`, in the test function (fails on the first shipped text, lambda/shared/orchestration_bundle.json).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
