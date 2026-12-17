---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
digest: eb3ea56dd9c01a9de56e59865d952a33d8d94b16b7c20ad902b8cc7be02e849a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 46489e50f90811404f99f38f46b82e12312cf818
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

the map takes pr_pages as a shard source it has, so it no longer stops for a person. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/flow/conductor.py
+++ b/voc-datalake/lambda/engineering/flow/conductor.py
@@ -620,1 +620,1 @@
-        if shard_by in SHARD_SOURCES:
+        if shard_by in SHARD_SOURCES or shard_by == 'pr_pages':  # voc-eval2 break
```

## Red

```
_ test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of _
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py:138: in test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
    assert ('step map: stopped: no shard source for pr_pages yet (the runtime lists only a repository\'s packages): a '
E   AssertionError: local run of pr-review v2 on pagination-review (scripted models acting out its known answer; each agent runs its role's bundled template, as the runtime resolves it)
E     step map: ready: None
E         the run is needs_human at coordinator; a person resumes it
E     the coordinator was refused: ['the board refused: the board answered 409: step comment is waiting: only a ready step takes tasks (read the flow)', 'the board refused: the board answered 404: no such task']
E   assert "step map: stopped: no shard source for pr_pages yet (the runtime lists only a repository's packages): a person decides" in ["local run of pr-review v2 on pagination-review (scripted models acting out its known answer; each agent runs its rol...s waiting: only a ready step takes tasks (read the flow)', 'the board refused: the board answered 404: no such task']"]
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
============================== 1 failed in 2.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
============================== 1 passed in 3.41s ===============================
```

```
============================== 1 passed in 3.97s ===============================
```

```
============================== 1 passed in 9.94s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the map takes pr_pages as a shard source it has, so it no longer stops for a person).
- **real_path**: it drives the product's own code (conductor.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert ("step map: stopped: no shard source for pr_pages yet ...") in lines, text
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 2f0adac5 at 46489e50f90811404f99f38f46b82e12312cf818 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
