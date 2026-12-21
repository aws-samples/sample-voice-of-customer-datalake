---
item: 7.625.00
test: voc-datalake/lambda/api/test/test_settings_model_surface_default.py::test_every_surface_names_its_built_in_default_to_any_reader
digest: 27d4de163319e2dfa1b127fd509d54afe0efb0894a93c8ad404a6d75c64706dd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_surface_default.py::test_every_surface_names_its_built_in_default_to_any_reader
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with all of 7.625.00's parts applied, unstaged: S3, S4, S4e and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

A surface's built-in default is named to an administrator only, so a member reads none. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -365,1 +365,1 @@
-                'built_in_default': surface_default(key),
+                'built_in_default': surface_default(key) if admin else '',
```

## Red

```
_________ test_every_surface_names_its_built_in_default_to_any_reader __________
<scratch>/voc-datalake/lambda/api/test/test_settings_model_surface_default.py:45: in test_every_surface_names_its_built_in_default_to_any_reader
    assert {s['key']: s.get('built_in_default') for s in payload['surfaces']} == {
E   AssertionError: assert {'chat': '', ...ype': '', ...} == {'chat': 'glo...pus-5-5', ...}
E     
E     Differing items:
E     {'agent_orchestrator': ''} != {'agent_orchestrator': 'global.anthropic.claude-opus-5-5'}
E     {'agent_reviewer': ''} != {'agent_reviewer': 'global.anthropic.claude-opus-5-5'}
E     {'chat': ''} != {'chat': 'global.anthropic.claude-sonnet-5-5'}
E     {'product_extract': ''} != {'product_extract': 'global.anthropic.claude-sonnet-5-5'}
E     {'agent_worker': ''} != {'agent_worker': 'global.anthropic.claude-sonnet-5-5'}...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_surface_default.py::test_every_surface_names_its_built_in_default_to_any_reader
============================== 1 failed in 2.30s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_surface_default.py::test_every_surface_names_its_built_in_default_to_any_reader
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 1.89s ===============================
```

```
============================== 1 passed in 1.98s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4e: the AI models page's Recommended is the model tuned for the surface)'s rules, the one the break above breaks (a surface's built-in default is named to an administrator only, so a member reads none).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
