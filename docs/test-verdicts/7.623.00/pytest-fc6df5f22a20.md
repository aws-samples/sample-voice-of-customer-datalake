---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_forms_v2_report_ai.py::TestTheSummary::test_the_model_check_passing_none_of_its_models_is_no_model
digest: ec89bb3b35b42d3bac9de69a249c8a935c0c7754ee565da6f52deb3beed2e451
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_forms_v2_report_ai.py::TestTheSummary::test_the_model_check_passing_none_of_its_models_is_no_model
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

When the model check passes none of its models, the form report summary raises the refusal instead of answering no model. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/forms_v2_report_ai.py
+++ b/voc-datalake/lambda/shared/forms_v2_report_ai.py
@@ -171,1 +171,1 @@
-    except NoModelAvailable:  # (the model check passes none of its models)
+    except ():  # (the model check passes none of its models)
```

## Red

```
__ TestTheSummary.test_the_model_check_passing_none_of_its_models_is_no_model __
<scratch>/voc-datalake/lambda/shared/test/test_forms_v2_report_ai.py:121: in test_the_model_check_passing_none_of_its_models_is_no_model
    assert code == 'no_model'
E   AssertionError: assert 'escaped' == 'no_model'
E     
E     - no_model
E     + escaped
FAILED <scratch>/voc-datalake/lambda/shared/test/test_forms_v2_report_ai.py::TestTheSummary::test_the_model_check_passing_none_of_its_models_is_no_model
============================== 1 failed in 1.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_forms_v2_report_ai.py::TestTheSummary::test_the_model_check_passing_none_of_its_models_is_no_model
============================== 1 passed in 1.46s ===============================
```

```
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (when the model check passes none of its models, the form report summary raises the refusal instead of answering no model).
- **real_path**: it drives the product's own code (forms_v2_report_ai.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
