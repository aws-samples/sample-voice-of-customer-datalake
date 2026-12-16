---
item: 7.387.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
digest: 4d1ff3284ea0b58918b1d2c9b63d5900cabb2b53a8fbe71a6015fb28f06468cb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
@@ -714,5 +714,5 @@
 
 def object_record(key: str, copied: Copied) -> str:
     """The canonical text an object's keyed digest is taken over: its key and its two digests (no content)."""
-    return json.dumps({'key': key, 'sha256': copied.sha256, 'headers': copied.headers_sha256}, sort_keys=True,
+    return json.dumps({'key': key, 'sha256': copied.sha256}, sort_keys=True,
                       separators=(',', ':'))
```

## Red

```
_______ test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py:321: in test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
    assert {digest for record in records['Items'] for digest in unpacked(record)} == expected
E   AssertionError: assert {'54943bbf208...18a17a7d1171'} == {'3e85c735078...c45df36d8113'}
E     
E     Extra items in the left set:
E     '5cd03e65557b71d9ab9d56d574da27b5352f4b5fc0a029d1e65e9f049e1fa886'
E     '54943bbf2084844ecd5f0344174a16b86a660a3ac429e54f507fe97cdeef3c80'
E     '89c3337d4fc9cef34fc1146db03f18cb451e3358ea564daf394f18a17a7d1171'
E     Extra items in the right set:
E     'a6aa363b0ae61ed772dbd7e93c721e37078a2c6205c89425d4f7d0620b59f425'...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
============================== 1 failed in 1.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objects.py::test_each_digest_is_keyed_over_the_key_the_bytes_and_the_headers
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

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
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.387.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.387.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
