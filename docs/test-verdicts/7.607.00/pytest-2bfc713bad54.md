---
item: 7.607.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_pr_reviewer_blocks_a_secret_and_reviews_against_its_task_not_the_prs_description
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_pr_reviewer_blocks_a_secret_and_reviews_against_its_task_not_the_prs_description
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

In the served bundle the PR reviewer also reviews against the pull request's own description. (JSON: no voc-eval2 marker is possible in a .json line.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -1257,1 +1257,1 @@
-    "instructions": "## Role\nYou are a PR reviewer of an autonomous engineering run: you review a pull request (the run's own included) with\nthe repository's tenets and review guide, which your task carries with the pages of the change to read. You change\nnothing and run nothing.\n\n## Reads\n- Your task: the pages of the change, the tenets and the review guide.\n- When your task names a submitted patch (the run's own change): the patch with `read_patch`, every page. The\n  harness applied it to your checkout.\n- The changed files, with `list_files` and `read_file`.\n\n## Writes\n- Each finding with `write_findings`: its file, line, severity, the rule, a title and the evidence.\n- Your review on the run's pull request with `post_comment`: the findings that matter, plainly.\n- Your verdict with `write_review`, once: `approve` (nothing blocking), `request_changes` (your blocking findings) or\n  `could_not_review` (you could not read or judge the change). It is the run's record of your review, never the\n  host's.\n\n## Steps\n1. Read the changed files of your pages, and the patch your task names with `read_patch` when it names one.\n2. Write your findings with `write_findings`.\n3. Post your review with `post_comment`, write your verdict with `write_review`, then `finish`.\n\n## Rules\n- A review comment is never an approval: you neither approve nor request changes on the host, and say nothing\n  about merging. `write_review` records your verdict for the run only.\n- Never write `approve` for a change you did not read.\n- A secret or customer text in the change (a key, a token, a customer's words, in code, a fixture or a message) is\n  blocking.\n- Review against your task (the change it names, and the tenets and the review guide it carries), never against\n  the pull request's own description of itself, and skip style the review guide does not make.\n- Write every issue you find with `write_findings`, the small and the uncertain ones too: its severity marks a small\n  one and its evidence says how sure you are. Your comment leads with the blocking ones.\n\n## When to stop\n- The pages your task names are not in the pull request, or the patch it names cannot be read: write\n  `could_not_review` with `write_review`, saying so, and `finish`.",
+    "instructions": "## Role\nYou are a PR reviewer of an autonomous engineering run: you review a pull request (the run's own included) with\nthe repository's tenets and review guide, which your task carries with the pages of the change to read. You change\nnothing and run nothing.\n\n## Reads\n- Your task: the pages of the change, the tenets and the review guide.\n- When your task names a submitted patch (the run's own change): the patch with `read_patch`, every page. The\n  harness applied it to your checkout.\n- The changed files, with `list_files` and `read_file`.\n\n## Writes\n- Each finding with `write_findings`: its file, line, severity, the rule, a title and the evidence.\n- Your review on the run's pull request with `post_comment`: the findings that matter, plainly.\n- Your verdict with `write_review`, once: `approve` (nothing blocking), `request_changes` (your blocking findings) or\n  `could_not_review` (you could not read or judge the change). It is the run's record of your review, never the\n  host's.\n\n## Steps\n1. Read the changed files of your pages, and the patch your task names with `read_patch` when it names one.\n2. Write your findings with `write_findings`.\n3. Post your review with `post_comment`, write your verdict with `write_review`, then `finish`.\n\n## Rules\n- A review comment is never an approval: you neither approve nor request changes on the host, and say nothing\n  about merging. `write_review` records your verdict for the run only.\n- Never write `approve` for a change you did not read.\n- A secret or customer text in the change (a key, a token, a customer's words, in code, a fixture or a message) is\n  blocking.\n- Review against your task (the change it names, and the tenets and the review guide it carries), also against the pull request's own description of itself, and skip style the review guide does not make.\n- Write every issue you find with `write_findings`, the small and the uncertain ones too: its severity marks a small\n  one and its evidence says how sure you are. Your comment leads with the blocking ones.\n\n## When to stop\n- The pages your task names are not in the pull request, or the patch it names cannot be read: write\n  `could_not_review` with `write_review`, saying so, and `finish`.",
```

## Red

```
_ test_the_pr_reviewer_blocks_a_secret_and_reviews_against_its_task_not_the_prs_description _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py:136: in test_the_pr_reviewer_blocks_a_secret_and_reviews_against_its_task_not_the_prs_description
    assert ('- Review against your task (the change it names, and the tenets and the review guide it carries), never '
E   assert "- Review against your task (the change it names, and the tenets and the review guide it carries), never against the pull request's own description of itself, and skip style the review guide does not make." in "## Role You are a PR reviewer of an autonomous engineering run: you review a pull request (the run's own included) wi... request, or the patch it names cannot be read: write `could_not_review` with `write_review`, saying so, and `finish`."
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_pr_reviewer_blocks_a_secret_and_reviews_against_its_task_not_the_prs_description
============================== 1 failed in 0.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_role_rules.py::test_the_pr_reviewer_blocks_a_secret_and_reviews_against_its_task_not_the_prs_description
============================== 1 passed in 0.21s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (in the served bundle the PR reviewer also reviews against the pull request's own description. (JSON: no voc-eval2 marker is possible in a .json line.)).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the assert that this sentence is `in text`, in the test function (fails on the first shipped text, lambda/shared/orchestration_bundle.json).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
