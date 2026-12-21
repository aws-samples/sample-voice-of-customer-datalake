---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_refuses_a_call_none_of_whose_models_passes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_refuses_a_call_none_of_whose_models_passes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A call none of whose models passes the check fails with a generic error instead of the no-model refusal callers handle. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -666,1 +666,1 @@
-        raise NoModelAvailable
+        raise RuntimeError('refused')
```

## Red

```
___________ test_converse_refuses_a_call_none_of_whose_models_passes ___________
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py:101: in test_converse_refuses_a_call_none_of_whose_models_passes
    converse.converse('hello', surface='enrichment')
<scratch>/voc-datalake/lambda/shared/converse.py:635: in converse
    return converse_detailed(
<scratch>/voc-datalake/lambda/shared/converse.py:731: in converse_detailed
    primary = _resolved_model(model_id, surface)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/converse.py:436: in _resolved_model
    return get_active_model_id(surface, call=True) if call else get_active_model_id(surface)
                                                                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/model_config.py:955: in get_active_model_id
    model = fallback_chain(resolved, surface, counted=False)[0]
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/model_config.py:666: in fallback_chain
    raise RuntimeError('refused')
E   RuntimeError: refused
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_refuses_a_call_none_of_whose_models_passes
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check.py::test_converse_refuses_a_call_none_of_whose_models_passes
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.18s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a call none of whose models passes the check fails with a generic error instead of the no-model refusal callers handle).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
