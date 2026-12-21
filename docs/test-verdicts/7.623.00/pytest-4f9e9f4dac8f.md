---
item: 7.623.00
test: voc-datalake/lambda/jobs/category_reprocess/test/test_replay_slices.py::TestPartialAndResume::test_a_refusal_ends_partial_and_a_resume_redoes_nothing_already_rewritten
digest: 0bac6e506b7ba325a29c5785fa0a83c73f17ec27c7cfdaece933878689a0d0c6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/category_reprocess/test/test_replay_slices.py::TestPartialAndResume::test_a_refusal_ends_partial_and_a_resume_redoes_nothing_already_rewritten
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A category reprocess job stopped by a refusal loses its resume point, so a resume redoes items already rewritten. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/category_reprocess/handler.py
+++ b/voc-datalake/lambda/jobs/category_reprocess/handler.py
@@ -866,1 +866,1 @@
-                        worker_token=token, resume_from=cursor, **jobs.scope_option(scope))
+                        worker_token=token, resume_from=None, **jobs.scope_option(scope))
```

## Red

```
_ TestPartialAndResume.test_a_refusal_ends_partial_and_a_resume_redoes_nothing_already_rewritten _
<scratch>/voc-datalake/lambda/jobs/category_reprocess/test/test_replay_slices.py:136: in test_a_refusal_ends_partial_and_a_resume_redoes_nothing_already_rewritten
    assert (view['resumable'], view.get('error'), view['updated']) == (True, NO_MODEL, 1)
E   AssertionError: assert (False, 'No m...can run).', 1) == (True, 'No mo...can run).', 1)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/category_reprocess/test/test_replay_slices.py::TestPartialAndResume::test_a_refusal_ends_partial_and_a_resume_redoes_nothing_already_rewritten
============================== 1 failed in 0.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/category_reprocess/test/test_replay_slices.py::TestPartialAndResume::test_a_refusal_ends_partial_and_a_resume_redoes_nothing_already_rewritten
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a category reprocess job stopped by a refusal loses its resume point, so a resume redoes items already rewritten).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
