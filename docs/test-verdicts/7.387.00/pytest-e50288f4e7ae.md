---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
digest: a80f6d50fc65378f283a57886b32921dc37e1115bcf5814491c5ba522ef59daa
verdict: ACCEPT
evaluator: voc-eval/243
author: voc-mp-d/author
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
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
@@ -388,5 +388,5 @@
 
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
E   AssertionError: assert {'14d63f70cee...5e1215e1cf99'} == {'6b5cb75bd5e...246f339c7cd2'}
E     
E     Extra items in the left set:
E     '14d63f70cee81f8f04b6496eafc65f8022ceabec67b10322153fd5754129b2dd'
E     'b671d51d01f7bf92d827bec4fece18be0563fb86377b5e493d115e1215e1cf99'
E     '26ce939593a17031a51125f5a36b1e535076c5ad51a7ba8335f3c1a1ae4ff65c'
E     Extra items in the right set:
E     '937e4c5b9903c8b7750fefa5f651cf0d21dfe46b0245f3299746e5b4fbf39ca4'...
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objects.py .           [100%]
========================= 1 passed, 1 warning in 0.90s =========================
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
