---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_held_surfaces_walk_is_exactly_its_own_chain_with_no_home_line_step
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_held_surfaces_walk_is_exactly_its_own_chain_with_no_home_line_step
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

With no check row yet, every fallback model is treated as failing, so calls cannot fall back past their first model. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -660,1 +660,1 @@
-    usable = walk(chain[0], chain[1:], read if isinstance(read, dict) else None, RANKED,
+    usable = walk(chain[0], chain[1:], read if isinstance(read, dict) else {model: False for model in chain[1:]}, RANKED,
```

## Red

```
__ test_a_held_surfaces_walk_is_exactly_its_own_chain_with_no_home_line_step ___
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py:191: in test_a_held_surfaces_walk_is_exactly_its_own_chain_with_no_home_line_step
    assert walked == tuple(model for model in chain if model != sol)
E   AssertionError: assert ('openai.gpt-...enai.gpt-5.4') == ()
E     
E     Left contains 4 more items, first extra item: 'openai.gpt-5.6-luna'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_held_surfaces_walk_is_exactly_its_own_chain_with_no_home_line_step
============================== 1 failed in 2.27s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_a_held_surfaces_walk_is_exactly_its_own_chain_with_no_home_line_step
============================== 1 passed in 2.97s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (with no check row yet, every fallback model is treated as failing, so calls cannot fall back past their first model).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
