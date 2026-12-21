---
item: 7.625.00
test: voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_it_reads_the_checks_row_alone_and_answers_its_verdicts
digest: d871c62306ebf215332d4ae94b245f522371c957a826c077b414e1932b3c7ff2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_it_reads_the_checks_row_alone_and_answers_its_verdicts
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (956c28fc7 with 7.625.00's first parts applied, unstaged: S3's hand-over 2 and voc-mp-d's -7621-2 and -7625-4) at 956c28fc7da744168f48f4d877bf66b90526081d (tree 8e1f81c1), the gate's own pinned command. The author's tree was not edited.

## Break

The check's own row is read but every model it names is answered as usable, whatever its verdict. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/model_config.py
+++ b/voc-datalake/lambda/shared/model_config.py
@@ -884,1 +884,2 @@
-    return _check_row(table_name)[0]
+    verdicts = _check_row(table_name)[0]
+    return verdicts and {model: True for model in verdicts}
```

## Red

```
_________ test_it_reads_the_checks_row_alone_and_answers_its_verdicts __________
<scratch>/voc-datalake/lambda/shared/test/test_model_config_check_row.py:40: in test_it_reads_the_checks_row_alone_and_answers_its_verdicts
    assert (model_config.check_row_verdicts(), table.keys) == ({'m-1': False, 'm-2': True}, [dict(model_pick.CHECK_KEY)])
E   AssertionError: assert ({'m-1': True...: 'current'}]) == ({'m-1': Fals...: 'current'}])
E     
E     At index 0 diff: {'m-1': True, 'm-2': True} != {'m-1': False, 'm-2': True}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_it_reads_the_checks_row_alone_and_answers_its_verdicts
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config_check_row.py::test_it_reads_the_checks_row_alone_and_answers_its_verdicts
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.625.00 (S3: the engineering runs and the plan step read the model check)'s rules, the one the break above breaks (the check's own row is read but every model it names is answered as usable, whatever its verdict).
- **real_path**: it drives the product's own code (model_config.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
