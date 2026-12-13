---
item: 7.591.00
test: voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
digest: 217d0bbc032df7a245af49ecd9eb18706d8565d1e9387ef37c6c54c0b88cae03
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
@@ -2842,1 +2842,1 @@
-                'keys': [key for key in keys if isinstance(key, str)] if isinstance(keys, list) else [],
+                'keys': list(keys) if isinstance(keys, list) else [],  # voc-eval2 break
```

## Red

```
E   AssertionError: assert {'count': 1, ...'more': False} == {'count': 1, ...'more': False}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'keys': ['01JE00000000000000000000C0', 3]} != {'keys': ['01JE00000000000000000000C0']}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
============================== 1 failed in 1.08s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_classification.py::TestErasure::test_the_job_view_carries_the_runs_holding_a_reached_engineering_run
============================== 1 passed in 2.41s ===============================
```

```
============================== 1 passed in 1.75s ===============================
```

```
============================== 1 passed in 1.11s ===============================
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
