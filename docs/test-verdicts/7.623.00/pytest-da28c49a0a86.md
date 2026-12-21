---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_capacity_fresh_quotas.py::test_a_checked_model_with_no_stored_code_is_learned_from_the_full_listing
digest: 2f2547f5c739cdc6ceb08c017d8882b6fe4aca496f3d78be78795498d59e241d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_capacity_fresh_quotas.py::test_a_checked_model_with_no_stored_code_is_learned_from_the_full_listing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A checked model with no stored code is re-read by codes alone instead of being learned from the full listing. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_capacity.py
+++ b/voc-datalake/lambda/shared/model_capacity.py
@@ -306,1 +306,1 @@
-        if stored is not None and all(_matching_name(name, codes) is not None for name in wanted):
+        if stored is not None and any(_matching_name(name, codes) is not None for name in wanted):
```

## Red

```
__ test_a_checked_model_with_no_stored_code_is_learned_from_the_full_listing ___
<scratch>/voc-datalake/lambda/shared/test/test_model_capacity_fresh_quotas.py:93: in test_a_checked_model_with_no_stored_code_is_learned_from_the_full_listing
    assert (reading[FABLE], quotas.calls) == ({'name': FABLE_QUOTA, 'tokens_per_minute': 400}, ['list'])
E   AssertionError: assert (None, ['get L-OPUS']) == ({'name': 'Gl...00}, ['list'])
E     
E     At index 0 diff: None != {'name': 'Global cross-region model inference tokens per minute for Anthropic Claude Fable 5.2', 'tokens_per_minute': 400}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_capacity_fresh_quotas.py::test_a_checked_model_with_no_stored_code_is_learned_from_the_full_listing
============================== 1 failed in 1.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_capacity_fresh_quotas.py::test_a_checked_model_with_no_stored_code_is_learned_from_the_full_listing
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.53s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a checked model with no stored code is re-read by codes alone instead of being learned from the full listing).
- **real_path**: it drives the product's own code (model_capacity.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
