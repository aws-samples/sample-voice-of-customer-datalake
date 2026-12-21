---
item: 7.623.00
test: voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_legacy_global_pick_that_stopped_passing_says_so
digest: b832da4f4d2ec4a92e70663fd8df60ae8768a1b5fc51b3225b34ce40fac4f986
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_legacy_global_pick_that_stopped_passing_says_so
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

The settings page no longer says what a legacy global pick that stopped passing falls to. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -390,2 +390,1 @@
-            **_fallback_key(_fallback_of(legacy_global, DEFAULT_SURFACE, check, verdicts, admin=admin),
-                            'model_id_fallback'),
+            **_fallback_key(None, 'model_id_fallback'),
```

## Red

```
____________ test_a_legacy_global_pick_that_stopped_passing_says_so ____________
<scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py:146: in test_a_legacy_global_pick_that_stopped_passing_says_so
    assert payload.get('model_id_fallback', {}).get('from') == SONNET55
E   AssertionError: assert None == 'global.anthropic.claude-sonnet-5-5'
E    +  where None = <built-in method get of dict object at 0xfa672546fdc0>('from')
E    +    where <built-in method get of dict object at 0xfa672546fdc0> = {}.get
E    +      where {} = <built-in method get of dict object at 0xfa672546cfc0>('model_id_fallback', {})
E    +        where <built-in method get of dict object at 0xfa672546cfc0> = {'available_models': [{'key': 'opus55', 'line': 'opus', 'rank': 3, 'id': 'global.anthropic.claude-opus-5-5', ...}, {'k...nnet', 'rank': 3, 'id': 'global.anthropic.claude-sonnet-5-5', ...}], 'custom_models': [], 'web_search_models': [], ...}.get
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_legacy_global_pick_that_stopped_passing_says_so
============================== 1 failed in 1.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_pickers.py::test_a_legacy_global_pick_that_stopped_passing_says_so
============================== 1 passed in 1.79s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

```
============================== 1 passed in 1.79s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (the settings page no longer says what a legacy global pick that stopped passing falls to).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
