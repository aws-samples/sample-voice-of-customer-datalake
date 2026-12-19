---
item: 7.591.00
test: voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
digest: 96ec49a8b37d00551a24a731807419e9a98f6a0727c9d839c3e1c7192edc596f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Part A's follow-up (the engineering bucket's erasure, 7.582.00's landing review; voc-lead's 12:03; TENETS.md D5): the two should-fixes its CHANGELOG named, voc-eval's test points and the validate fin…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The job view no longer drops the keys that are not strings from a kept list, so the holding-runs list passes a non-string run id through. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2873,1 +2873,1 @@
-                'keys': [key for key in keys if isinstance(key, str)] if isinstance(keys, list) else [],
+                'keys': list(keys) if isinstance(keys, list) else [],  # voc-eval2 break
```

## Red

```
_ TestErasure.test_the_job_view_carries_the_runs_holding_a_reached_engineering_run _
<scratch>/voc-datalake/lambda/api/test/test_settings_classification.py:215: in test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
    assert view['engineering_runs_holding'] == {'count': 1, 'keys': ['01JE00000000000000000000C0'], 'more': False}
E   AssertionError: assert {'count': 1, ...'more': False} == {'count': 1, ...'more': False}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'keys': ['01JE00000000000000000000C0', 3]} != {'keys': ['01JE00000000000000000000C0']}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
============================== 1 failed in 2.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 1.98s ===============================
```

```
============================== 1 passed in 1.99s ===============================
```

## Reasons

- **tests_item**: the test pins one of part A's follow-up's rules, the one the break above breaks (the job view no longer drops the keys that are not strings from a kept list, so the holding-runs list passes a non-string run id through.).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The first assert, view['engineering_runs_holding'] == {'count': 1, 'keys': ['01JE00000000000000000000C0'], 'more': False}, fails because keys is now ['01JE...C0', 3]. Putting back the patch's own change (dropping the name from the loop) was not chosen: view['engineering_runs_holding'] would raise KeyError before the assert compares anything.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
