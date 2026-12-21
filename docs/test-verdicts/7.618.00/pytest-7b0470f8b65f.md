---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_settings_model_check.py::test_a_fresh_check_is_read_as_stored
digest: acb67db60922450c37ed889044af171c509a010512f86e3af862cf4dbe5f2298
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



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_check.py::test_a_fresh_check_is_read_as_stored
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

The view gives every verdict the error's words. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -518,1 +518,1 @@
-    words = WHYS.get(entry.status, WHYS[MALFORMED])
+    words = WHYS[MALFORMED]
```

## Red

```
_____________________ test_a_fresh_check_is_read_as_stored _____________________
<scratch>/voc-datalake/lambda/api/test/test_settings_model_check.py:100: in test_a_fresh_check_is_read_as_stored
    assert body['models'] == [{'model_id': 'm', 'family': 'claude', 'passes': False, 'status': 'no_quota',
E   AssertionError: assert [{'model_id':..._quota', ...}] == [{'model_id':..._quota', ...}]
E     
E     At index 0 diff: {'model_id': 'm', 'family': 'claude', 'passes': False, 'status': 'no_quota', 'why': 'The stored check holds no readable verdict for this model: check again.', 'carried': False, 'last_failure': None} != {'model_id': 'm', 'family': 'claude', 'passes': False, 'status': 'no_quota', 'why': 'The tokens-per-minute quota for this model is 0 in this account.', 'carried': False, 'last_failure': None}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_check.py::test_a_fresh_check_is_read_as_stored
============================== 1 failed in 1.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_check.py::test_a_fresh_check_is_read_as_stored
============================== 1 passed in 1.83s ===============================
```

```
============================== 1 passed in 1.83s ===============================
```

```
============================== 1 passed in 1.84s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (the view gives every verdict the error's words).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at b737a8ada: the Break above is the earlier one's rule on the code as 7.623.00 (S2a) left it (the same rule (the view gives each verdict its own words), on `_why`, where S2a moved the view's words); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
