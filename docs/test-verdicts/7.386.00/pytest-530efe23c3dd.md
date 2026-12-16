---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_holds_key_reads_past_a_page_of_its_own_delete_markers
digest: 8648db81f3824e912849d3e77ce20c24e91b5cf4228499839578097787308c73
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_holds_key_reads_past_a_page_of_its_own_delete_markers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The listing stops at the first page with no version of the key, a page of its own delete markers too.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -867,7 +867,7 @@
         if any(entry.get('Key') == key and entry.get('VersionId') for entry in page.get('Versions', [])):
             return True
         listed = [*page.get('Versions', []), *page.get('DeleteMarkers', [])]
-        if any(entry.get('Key') != key for entry in listed):
+        if not any(entry.get('Key') == key for entry in page.get('Versions', [])):
             return False
     return False
 
```

## Red

```
__________ test_holds_key_reads_past_a_page_of_its_own_delete_markers __________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:552: in test_holds_key_reads_past_a_page_of_its_own_delete_markers
    assert retention.holds_key(s3, BUCKET, 'raw/a.json')
E   AssertionError: assert False
E    +  where False = <function holds_key at 0xec18c8d94bf0>(<MagicMock id='259591177302576'>, 'test-raw-data-bucket', 'raw/a.json')
E    +    where <function holds_key at 0xec18c8d94bf0> = retention.holds_key
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_holds_key_reads_past_a_page_of_its_own_delete_markers
============================== 1 failed in 0.14s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_holds_key_reads_past_a_page_of_its_own_delete_markers
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

- **Tests the item.** Holds key reads past a page of its own delete markers.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the listing stops at the first page with no version of the key, a page of its own delete markers too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
