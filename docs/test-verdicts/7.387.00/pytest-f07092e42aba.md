---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_copy_keys_are_the_ones_an_erasure_deletes
digest: 8f9a5ae670b2f865d7295175a44c87e95a1818f07ae655ab1887f7d7a1eadf0a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2g2 of the migration into default: the object copy (docs/multi-workspace.md, "What moves: the S3 prefixes").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_copy_keys_are_the_ones_an_erasure_deletes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A folder marker's copy loses its trailing slash, a key no erasure deletes.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -132,7 +132,7 @@
         raise ValueError('only raw/ and silver/ objects are copied')
     if any(part in ('.', '..') for part in key.split('/')) or '//' in key:
         raise ValueError('an object key with a //, . or .. segment is never copied')
-    return f'ws/{ws}/{key}'
+    return f'ws/{ws}/{key}'.rstrip('/')
 
 
 @dataclass(frozen=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:160: in test_the_copy_keys_are_the_ones_an_erasure_deletes
E   AssertionError: assert 'ws/ws_01M986...G1VF81XRG/raw' == 'ws/ws_01M986...1VF81XRG/raw/'
E     
E     - ws/ws_01M98602RJDPE6A2AG1VF81XRG/raw/
E     ?                                     -
E     + ws/ws_01M98602RJDPE6A2AG1VF81XRG/raw
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_the_copy_keys_are_the_ones_an_erasure_deletes
========================= 1 failed, 1 warning in 1.56s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.11s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The copy keys are the ones an erasure deletes.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a folder marker's copy loses its trailing slash, a key no erasure deletes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
