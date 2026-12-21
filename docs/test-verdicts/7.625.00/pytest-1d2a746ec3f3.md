---
item: 7.625.00
test: voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_on_kiro_the_check_refuses_nothing
digest: 742e8dcf3a7ebf253f12e037631187e86f2b3007c423cb7003ca67b15516349e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_on_kiro_the_check_refuses_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

A choice for roles that all run on Kiro is refused when Bedrock's model check fails that model, instead of the check refusing nothing on Kiro. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -151,1 +151,1 @@
-    if not choice or set(roles) <= on_kiro(env):
+    if not choice or set(roles) <= on_kiro(env) and bedrock_model(choice, '') not in failing_now():
```

## Red

```
____________________ test_on_kiro_the_check_refuses_nothing ____________________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_models_check.py:76: in test_on_kiro_the_check_refuses_nothing
    assert status == 200
E   assert 400 == 200
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_on_kiro_the_check_refuses_nothing
============================== 1 failed in 2.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_models_check.py::test_on_kiro_the_check_refuses_nothing
============================== 1 passed in 2.12s ===============================
```

```
============================== 1 passed in 2.14s ===============================
```

```
============================== 1 passed in 2.04s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (a choice for roles that all run on Kiro is refused when Bedrock's model check fails that model, instead of the check refusing nothing on Kiro).
- **real_path**: it drives the product's own code (model_choices.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
