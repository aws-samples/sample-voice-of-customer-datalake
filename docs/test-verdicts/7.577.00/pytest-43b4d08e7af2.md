---
item: 7.577.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
digest: 9ebbdf4f204f0241e9abea15a256593e6e7d0ceb905f20b25edd1d6c21f0f394
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
@@ -556,7 +556,7 @@
                                      'memory-imports/', 'import:processed/',
                                      # 3g3-c Option A: E2's ``engineering-objects`` step, the engineering workspace
                                      # bucket's ``ws/default/`` by M1's name for it (``engineering_bucket_counts``)
-                                     'engineering workspace:ws/default/'})
+                                     })
 
 
 def awaiting_step(name: str, kind: str) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:390: in test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
E   AssertionError: assert False is True
E    +  where False = Check(precondition=0, name='s3_prefixes', passed=False, detail='objects of a family with no workspace form or no M2 step yet: engineering workspace:ws/default/ (1 versions)').passed
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test pins one of the slice's rules for the engineering bucket, the one the break breaks.
- **real_path**: it drives `migration_quiet.py`'s (or M1's) own counting over the test's listing fake; what it asserts
  is that code's answer.
- **fails_on_break**: with the break above it fails at the test's own `assert script.prefixes_check(...)[0].passed is passed` (line 390), after its three count assertions pass.
- **not_tautology**: the expected counts and kinds are the test's literals; the break changes only the product line.
- **stable_3x**: three green runs alone on the tree as it is.
- **runs_in_gate**: a pytest of the migration suite, named by itself.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
