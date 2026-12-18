---
item: 7.615.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_rows_keys_are_never_refused_even_when_every_name_reads_as_a_secret
digest: 69c84d6bea687fce12dce589af3420f0189f44c91f55f5fd5fb7ea007329954a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_rows_keys_are_never_refused_even_when_every_name_reads_as_a_secret
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

The own attributes not checked (my pre-judge's break t614s e1). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -399,1 +399,1 @@
-    kept = {name: value for name, value in item.items() if name in TABLE_KEY or not is_secret_name(name)}
+    kept = dict(item)
```

## Red

```
__ test_a_rows_keys_are_never_refused_even_when_every_name_reads_as_a_secret ___
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py:130: in test_a_rows_keys_are_never_refused_even_when_every_name_reads_as_a_secret
    assert ([sorted(row) for row in rows], manifest['settings']['secret_named_fields_refused']) == (
E   AssertionError: assert ([['brand_nam...k', 'sk']], 1) == ([['pk', 'sk'...k', 'sk']], 6)
E     
E     At index 0 diff: [['brand_name', 'pk', 'sk'], ['categories', 'pk', 'sk', 'updated_by'], ['pk', 'sk', 'title'], ['guidelines', 'integrations', 'pk', 'sk']] != [['pk', 'sk'], ['pk', 'sk'], ['pk', 'sk'], ['pk', 'sk']]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_rows_keys_are_never_refused_even_when_every_name_reads_as_a_secret
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_rows_keys_are_never_refused_even_when_every_name_reads_as_a_secret
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (the own attributes not checked (my pre-judge's break t614s e1)).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
