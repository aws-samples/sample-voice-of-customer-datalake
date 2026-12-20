---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
digest: 81cc61d44d30e04b90f1ba1814217e69a535ad3fe1df78cdfcb7ddf23e9b15a7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

A zero quota's words no longer say it is this account's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -133,1 +133,1 @@
-    'no_quota': 'The tokens-per-minute quota for this model is 0 in this account.',
+    'no_quota': 'The tokens-per-minute quota for this model is 0.',
```

## Red

```
___________________ test_the_view_says_each_verdict_in_words ___________________
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:473: in test_the_view_says_each_verdict_in_words
    assert model_check.view(model_check.stored(table, now=NOW + 1), now=NOW + 1, order=[OPUS, HAIKU]) == {
E   AssertionError: assert {'checked_at'...': False, ...} == {'checked_at'...': False, ...}
E     
E     Omitting 5 identical items, use -vv to show
E     Differing items:
E     {'models': [{'model_id': 'global.anthropic.claude-opus-5-5', 'family': 'claude', 'passes': True, 'status': 'available'....}, {'model_id': 'global.anthropic.claude-haiku-5-5', 'family': 'claude', 'passes': False, 'status': 'no_quota', ...}]} != {'models': [{'model_id': 'global.anthropic.claude-opus-5-5', 'family': 'claude', 'passes': True, 'status': 'available'....}, {'model_id': 'global.anthropic.claude-haiku-5-5', 'family': 'claude', 'passes': False, 'status': 'no_quota', ...}]}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
============================== 1 failed in 1.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
============================== 1 passed in 1.50s ===============================
```

```
============================== 1 passed in 1.51s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (a zero quota's words no longer say it is this account's).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
