---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

An object's digest record leaves out its headers' digest.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -486,5 +486,5 @@
 
 def object_record(key: str, copied: Copied) -> str:
     """The canonical text an object's keyed digest is taken over: its key and its two digests (no content)."""
-    return json.dumps({'key': key, 'sha256': copied.sha256, 'headers': copied.headers_sha256}, sort_keys=True,
+    return json.dumps({'key': key, 'sha256': copied.sha256}, sort_keys=True,
                       separators=(',', ':'))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:321: in test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
E   AssertionError: assert {'7aa3f10b30f...b284952cda3e'} == {'0fa456d9362...6314dbce3d02'}
E     
E     Extra items in the left set:
E     'bf19e6770f40df2f4e5032ff18aad06572515b8c384d7e6ed16bb284952cda3e'
E     '884d819381a7a00d33f3e36a259a699bfd6d8a33f160165a84e1a80936a95ea1'
E     '7aa3f10b30fdaca482c9140f27fdac3aea50624d4d06444e279bac3db2cee5d1'
E     Extra items in the right set:
E     '0fa456d9362c8d7eb3fb33c8ea594fdb5ae35e611e6058a83a6af9064f3b8023'...
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.23s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 1.22s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each digest is keyed over the key the bytes and the headers.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py objects` and its engine `migration_objects.py`), loaded by path and run against moto's DynamoDB, KMS and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (an object's digest record leaves out its headers' digest), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.387.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
