---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_only_the_data_path_walks_past_the_model_check
digest: cf895fb141d9a6899d9e3507b3d7db9854a037dca528c0d7004d67d20e39d92d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: d66fc1a34e114f0db112ab4bc4d27409d4fd64fd
tree: 25887c961b6240a9060217009c6c052f3427e417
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_only_the_data_path_walks_past_the_model_check
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The document merger job walks past the model check as if it were on the data path, so it is never refused. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/document_merger/handler.py
+++ b/voc-datalake/lambda/jobs/document_merger/handler.py
@@ -247,1 +247,1 @@
-    content = converse(prompt=user_prompt, system_prompt=system_prompt, max_tokens=max_tokens, surface='documents',
+    content = converse(prompt=user_prompt, system_prompt=system_prompt, max_tokens=max_tokens, surface='documents', never_refused=True,
```

## Red

```
______________ test_only_the_data_path_walks_past_the_model_check ______________
<scratch>/voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py:221: in test_only_the_data_path_walks_past_the_model_check
    assert _all_uses() - ALLOWED == set(), (
E   AssertionError: only the data path (ingestion) may walk past the model check (never refused, only re-ordered and counted; Bedrock the judge): jobs and runs stay refused
E   assert {('lambda/job...ver_refused')} == set()
E     
E     Extra items in the left set:
E     ('lambda/jobs/document_merger/handler.py', 'handle_job', 'never_refused')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_only_the_data_path_walks_past_the_model_check
============================== 1 failed in 8.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_only_the_data_path_walks_past_the_model_check
============================== 1 passed in 6.51s ===============================
```

```
============================== 1 passed in 6.33s ===============================
```

```
============================== 1 passed in 6.36s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the document merger job walks past the model check as if it were on the data path, so it is never refused).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 25887c96 at d66fc1a34e114f0db112ab4bc4d27409d4fd64fd (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
