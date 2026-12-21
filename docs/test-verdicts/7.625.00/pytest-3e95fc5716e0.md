---
item: 7.625.00
test: voc-datalake/lambda/api/test/test_settings_model_page_words.py::test_every_id_the_answer_names_has_a_label
digest: 7e7f58fce261c8bc76d199a655499e14e67cecf409ed57d722dccafd84efa422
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

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_settings_model_page_words.py::test_every_id_the_answer_names_has_a_label
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first and second parts applied, unstaged: S3, S4's hand-over 1 and voc-mp-d's -7621-2, -7625-4 and gaps parts A and B) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

Only the first model the check fails is listed apart, so the other failing ids the answer names have no label. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -383,1 +383,1 @@
-            'unavailable_models': unavailable,
+            'unavailable_models': unavailable[:1],
```

## Red

```
__________________ test_every_id_the_answer_names_has_a_label __________________
<scratch>/voc-datalake/lambda/api/test/test_settings_model_page_words.py:66: in test_every_id_the_answer_names_has_a_label
    assert named <= labelled
E   AssertionError: assert {'global.anth...e-sonnet-5-5'} <= {'global.anth...ude-sonnet-5'}
E     
E     Extra items in the left set:
E     'global.anthropic.claude-sonnet-5-5'
E     'global.anthropic.claude-haiku-5-5'
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_model_page_words.py::test_every_id_the_answer_names_has_a_label
============================== 1 failed in 1.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_model_page_words.py::test_every_id_the_answer_names_has_a_label
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S4: the AI models page and the pickers say the model check)'s rules, the one the break above breaks (only the first model the check fails is listed apart, so the other failing ids the answer names have no label).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
