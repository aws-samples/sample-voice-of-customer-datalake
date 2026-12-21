---
item: 7.625.00
test: voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_another_releases_row_is_no_check_yet
digest: 33d814a2bd518222cd51c432195b5e7db6ad5f7b2238109dfe4a98da0b1a349a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_another_releases_row_is_no_check_yet
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

Another release's check row is read as this release's verdicts. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -884,1 +884,2 @@
-    return _check_row(table_name)[0]
+    check, check_read = _read_row(table_name, CHECK_KEY)
+    return verdicts_of(check) if check_read else None
```

## Red

```
__________________ test_another_releases_row_is_no_check_yet ___________________
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check_row.py:45: in test_another_releases_row_is_no_check_yet
    assert model_config.check_row_verdicts() is None
E   AssertionError: assert {'m-1': False} is None
E    +  where {'m-1': False} = <function check_row_verdicts at 0xf04726182a30>()
E    +    where <function check_row_verdicts at 0xf04726182a30> = model_config.check_row_verdicts
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_another_releases_row_is_no_check_yet
============================== 1 failed in 1.40s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_another_releases_row_is_no_check_yet
============================== 1 passed in 1.33s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (another release's check row is read as this release's verdicts).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
