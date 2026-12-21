---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
digest: 2daaa7d191806ef34cfd201da9d002b1d6455d4857c36eb12954266199aab66a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

A zero quota's words no longer say it is this account's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -137,1 +137,1 @@
-    'no_quota': 'The tokens-per-minute quota for this model is 0 in this account.',
+    'no_quota': 'The tokens-per-minute quota for this model is 0.',
```

## Red

```
___________________ test_the_view_says_each_verdict_in_words ___________________
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:516: in test_the_view_says_each_verdict_in_words
    assert model_check.view(model_check.stored(table, now=NOW + 1), now=NOW + 1, order=[OPUS, HAIKU]) == {
E   AssertionError: assert {'checked_at'...': False, ...} == {'checked_at'...': False, ...}
E     
E     Omitting 5 identical items, use -vv to show
E     Differing items:
E     {'models': [{'model_id': 'global.anthropic.claude-opus-5-5', 'family': 'claude', 'passes': True, 'status': 'available'....}, {'model_id': 'global.anthropic.claude-haiku-5-5', 'family': 'claude', 'passes': False, 'status': 'no_quota', ...}]} != {'models': [{'model_id': 'global.anthropic.claude-opus-5-5', 'family': 'claude', 'passes': True, 'status': 'available'....}, {'model_id': 'global.anthropic.claude-haiku-5-5', 'family': 'claude', 'passes': False, 'status': 'no_quota', ...}]}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
============================== 1 failed in 1.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_the_view_says_each_verdict_in_words
============================== 1 passed in 1.55s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

```
============================== 1 passed in 1.46s ===============================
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
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
