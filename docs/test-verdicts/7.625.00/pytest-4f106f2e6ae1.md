---
item: 7.625.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_with_no_check_yet_every_model_runs_as_chosen
digest: 265b0424f4df097f36cbf6136be87a9320dee335ba417029dfdbf1f65f33ad57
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_with_no_check_yet_every_model_runs_as_chosen
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

With no model check, a start drops the run's model choice instead of running every model as chosen. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/model_check_start.py
+++ b/voc-datalake/lambda/engineering/runtime/model_check_start.py
@@ -82,2 +82,2 @@
-    if verdicts is None:
-        return Judged(choice, dict(roles), ())
+    if verdicts is None:
+        return Judged('', dict(roles), ())
```

## Red

```
______________ test_with_no_check_yet_every_model_runs_as_chosen _______________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py:42: in test_with_no_check_yet_every_model_runs_as_chosen
    assert _judged('opus', {'fixer': 'haiku'}, None) == model_check_start.Judged('opus', {'fixer': 'haiku'}, ())
E   AssertionError: assert Judged(choice...u'}, falls=()) == Judged(choice...u'}, falls=())
E     
E     Omitting 2 identical items, use -vv to show
E     Differing attributes:
E     ['choice']
E     
E     Drill down into differing attribute choice:
E       choice: '' != 'opus'
E       - opus
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_with_no_check_yet_every_model_runs_as_chosen
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_start_model_check.py::test_with_no_check_yet_every_model_runs_as_chosen
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (with no model check, a start drops the run's model choice instead of running every model as chosen).
- **real_path**: it drives the product's own code (model_check_start.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
