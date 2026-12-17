---
item: 7.577.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
digest: 64fdabdac47f86a655c68cf12e1109b4b9cc2e7fdcffca3e65c003f1db15e9a0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 1 (7.577.00, voc-mp-e's working 7.598.00): M1 places the engineering agents' rows and objects as moving; the
engineering workspace bucket is counted by key (`ws/default/` moves by E2's stepped prefix, every workspace's
`ws/<id>/` is shown as kept, anything else is unplaced), and `--max-pages` caps the whole bucket.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 56 (0cee5f603, tree 2dbe9b42f), the
gate's own pinned command; pre-judged GO at 75d64c266 (voc-eval2's 13:42), judged again here.

## Break

The engineering bucket's `ws/default/` is not one of M1's stepped prefixes, so M1's `s3_prefixes` refuses it though E2's step copies it. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -583,7 +583,7 @@
                                      'memory-imports/', 'import:processed/',
                                      # 3g3-c Option A: E2's ``engineering-objects`` step, the engineering workspace
                                      # bucket's ``ws/default/`` by M1's name for it (``engineering_bucket_counts``)
-                                     'engineering workspace:ws/default/'})
+                                     })
 
 
 def awaiting_step(name: str, kind: str) -> bool:
```

## Red

```
_ test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:391: in test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
    assert script.prefixes_check(lambda _pages, found=counts: found, 5)[0].passed is passed
E   AssertionError: assert False is True
E    +  where False = Check(precondition=0, name='s3_prefixes', passed=False, detail='objects of a family with no workspace form or no M2 step yet: engineering workspace:ws/default/ (1 versions)').passed
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
============================== 1 failed in 1.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

## Reasons

- **tests_item**: the test pins one of the slice's rules for the engineering bucket, the one the break breaks.
- **real_path**: it drives `migration_quiet.py`'s (or M1's) own counting over the test's listing fake; what it asserts
  is that code's answer.
- **fails_on_break**: with the break above it fails at the test's own `assert script.prefixes_check(...)[0].passed is passed` (line 390), after its three count assertions pass.
- **not_tautology**: the expected counts and kinds are the test's literals; the break changes only the product line.
- **stable_3x**: three green runs alone on the tree as it is.
- **runs_in_gate**: a pytest of the migration suite, named by itself.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
