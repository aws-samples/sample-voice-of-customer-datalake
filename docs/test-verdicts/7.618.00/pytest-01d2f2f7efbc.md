---
item: 7.618.00
test: voc-datalake/lambda/shared/test/test_model_check.py::test_every_model_a_picker_can_offer_is_checked_the_agents_own_only_under_global_the_gpt_ones_only_while_offered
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check.py::test_every_model_a_picker_can_offer_is_checked_the_agents_own_only_under_global_the_gpt_ones_only_while_offered
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (0e0dec2a1 with every 7.618.00 hand-over voc-lead had taken by 04:34 applied, unstaged: voc-mp-d's eight, voc-mp-g's resume-mark pin, frame wait, cursor v3, engineering reads fix and overflow fix, and voc-mp-e's S1) at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (tree 15c13dce), the gate's own pinned command. The author's tree was not edited.

## Break

The web search surface's GPT models are checked even while no plugin reads with them. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_check.py
+++ b/voc-datalake/lambda/shared/model_check.py
@@ -206,1 +206,1 @@
-    if web_search:
+    if True:
```

## Red

```
_ test_every_model_a_picker_can_offer_is_checked_the_agents_own_only_under_global_the_gpt_ones_only_while_offered _
<scratch>/voc-datalake/lambda/shared/test/test_model_check.py:94: in test_every_model_a_picker_can_offer_is_checked_the_agents_own_only_under_global_the_gpt_ones_only_while_offered
    assert model_check.offered(scope='eu', web_search=False) == claude
E   AssertionError: assert [('global.ant...claude'), ...] == [('global.ant...claude'), ...]
E     
E     Left contains 5 more items, first extra item: ('openai.gpt-5.6-luna', 'web_search')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_every_model_a_picker_can_offer_is_checked_the_agents_own_only_under_global_the_gpt_ones_only_while_offered
============================== 1 failed in 1.31s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check.py::test_every_model_a_picker_can_offer_is_checked_the_agents_own_only_under_global_the_gpt_ones_only_while_offered
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

```
============================== 1 passed in 1.29s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.618.00 (which models the deployment can call: the stored check, S1)'s rules, the one the break above breaks (the web search surface's GPT models are checked even while no plugin reads with them).
- **real_path**: it drives the product's own code (model_check.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
