---
item: 7.615.00
test: voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_runtime_writes_its_row_create_only
digest: 6da46a0ec6ba0d7fa51b9deebce64091c8895929f67f9cc36fd7715a026922cb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_runtime_writes_its_row_create_only
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The result row is put over any row, with no condition. In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/handler.py
+++ b/voc-datalake/lambda/engineering/runtime/handler.py
@@ -2319,1 +2319,1 @@
-        put_new_audit_row(_settings_table(os.environ['ENGINEERING_SETTINGS_TABLE']), item)
+        _settings_table(os.environ['ENGINEERING_SETTINGS_TABLE']).put_item(Item=item)
```

## Red

```
_________________ test_the_runtime_writes_its_row_create_only __________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py:402: in test_the_runtime_writes_its_row_create_only
    assert [put.get('ConditionExpression') for put in table.puts] == ['attribute_not_exists(pk)']
E   AssertionError: assert [None] == ['attribute_not_exists(pk)']
E     
E     At index 0 diff: None != 'attribute_not_exists(pk)'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_runtime_writes_its_row_create_only
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_kiro_models_run.py::test_the_runtime_writes_its_row_create_only
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the result row is put over any row, with no condition).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its list gets `[None]`.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
