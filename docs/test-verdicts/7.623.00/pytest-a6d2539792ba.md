---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failing_model_is_never_in_the_walk
digest: 4d9c1b33accc8fc360209dc9650c0e35e848f9f8715e388d189dacb6753858e8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failing_model_is_never_in_the_walk
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

This release's check row counts as this release's only when it holds no models, so a real check is ignored and failing models are walked. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_pick.py
+++ b/voc-datalake/lambda/shared/model_pick.py
@@ -91,1 +91,1 @@
-    return isinstance(item, Mapping) and item.get('release') == release
+    return isinstance(item, Mapping) and item.get('release') == release and 'models' not in item
```

## Red

```
__________________ test_a_failing_model_is_never_in_the_walk ___________________
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py:77: in test_a_failing_model_is_never_in_the_walk
    assert SONNET55 not in fallback_chain(HAIKU55, 'enrichment')
E   AssertionError: assert 'global.anthropic.claude-sonnet-5-5' not in ('global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-sonnet-5', 'global.anthropic.claude-sonnet-4-6', 'global.anthropic.claude-haiku-4-5-20251001-v1:0')
E    +  where ('global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-sonnet-5', 'global.anthropic.claude-sonnet-4-6', 'global.anthropic.claude-haiku-4-5-20251001-v1:0') = fallback_chain('global.anthropic.claude-haiku-5-5', 'enrichment')
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failing_model_is_never_in_the_walk
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_failing_model_is_never_in_the_walk
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (this release's check row counts as this release's only when it holds no models, so a real check is ignored and failing models are walked).
- **real_path**: it drives the product's own code (model_pick.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
