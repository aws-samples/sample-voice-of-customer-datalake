---
item: 7.618.00
test: voc-datalake/lambda/api/test/test_settings_model_check.py::test_the_read_answers_the_stored_check_and_says_a_check_it_started_or_met_is_under_way[started-True]
digest: 564bcc9f1a571cb78e0e8f205b744fc6fdf8bdb4c717ac67c45fb26b2379810b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_settings_model_check.py::test_the_read_answers_the_stored_check_and_says_a_check_it_started_or_met_is_under_way[started-True]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

The read no longer says a check it started is under way. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -503,1 +503,1 @@
-    answer['under_way'] = answer['under_way'] or started in (model_check.STARTED, model_check.UNDER_WAY)
+    answer['under_way'] = answer['under_way']
```

## Red

```
_ test_the_read_answers_the_stored_check_and_says_a_check_it_started_or_met_is_under_way[started-True] _
<scratch>/voc-datalake/lambda/api/test/test_settings_model_check.py:87: in test_the_read_answers_the_stored_check_and_says_a_check_it_started_or_met_is_under_way
    assert body == {'checked_at': 1, 'release': '7.617.0', 'under_way': under_way, 'expired': True,
E   AssertionError: assert {'checked_at'...d': True, ...} == {'checked_at'...d': True, ...}
E     
E     Omitting 5 identical items, use -vv to show
E     Differing items:
E     {'under_way': False} != {'under_way': True}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_check.py::test_the_read_answers_the_stored_check_and_says_a_check_it_started_or_met_is_under_way[started-True]
============================== 1 failed in 1.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_check.py::test_the_read_answers_the_stored_check_and_says_a_check_it_started_or_met_is_under_way[started-True]
============================== 1 passed in 1.91s ===============================
```

```
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 1.91s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (the read no longer says a check it started is under way).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
