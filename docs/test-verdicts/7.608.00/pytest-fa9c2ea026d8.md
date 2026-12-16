---
item: 7.608.00
test: voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
digest: e6d3b49048b7bf1f55c92b82fa0204ee1191d793007d4056b0f9d2d8f9b9b3d7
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
<scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py:137: in test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
    assert ('step map: stopped: no shard source for pr_pages yet (the runtime lists only a repository\'s packages): a '
E   AssertionError: local run of pr-review v2 on pagination-review (scripted models acting out its known answer; each agent runs its role's bundled template, as the runtime resolves it)
E     step map: ready: None
E         the run is needs_human at coordinator; a person resumes it
E     the coordinator was refused: ['the board refused: the board answered 409: step comment is waiting: only a ready step takes tasks (read the flow)', 'the board refused: the board answered 404: no such task']
E   assert "step map: stopped: no shard source for pr_pages yet (the runtime lists only a repository's packages): a person decides" in ["local run of pr-review v2 on pagination-review (scripted models acting out its known answer; each agent runs its rol...s waiting: only a ready step takes tasks (read the flow)', 'the board refused: the board answered 404: no such task']"]
FAILED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/orchestration/test/test_orchestration_local_run.py::test_the_pr_review_case_stops_at_its_map_then_reviews_but_cannot_comment_on_a_pull_request_it_has_none_of
============================== 1 passed in 1.74s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.82s ===============================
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
