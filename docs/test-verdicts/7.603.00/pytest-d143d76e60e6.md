---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_each_prefix_walks_gone_source_is_named_by_its_family[raw-bucket-s3p-silver/web/f1/20260101T000000000000Z-0a0b0c0d.json-silver]
digest: ba625108d13be0c8ed0659125b3e242ca6fdad12d6a0f89d82f354f707d0334c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_each_prefix_walks_gone_source_is_named_by_its_family[raw-bucket-s3p-silver/web/f1/20260101T000000000000Z-0a0b0c0d.json-silver]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A gone source is named by its walk's source prefix instead of its family. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4347,1 +4347,1 @@
-            named += [{'family': each.family, 'key': source}
+            named += [{'family': each.source, 'key': source}  # voc-eval2 break
```

## Red

```
_ test_each_prefix_walks_gone_source_is_named_by_its_family[raw-bucket-s3p-silver/web/f1/20260101T000000000000Z-0a0b0c0d.json-silver] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:223: in test_each_prefix_walks_gone_source_is_named_by_its_family
    assert report.get('objects_gone_named') == [{'family': family, 'key': key, 'kind': NO_TOMBSTONE}]
E   AssertionError: assert [{'family': '... tombstone)'}] == [{'family': '... tombstone)'}]
E     
E     At index 0 diff: {'family': 'silver/', 'key': 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', 'kind': 'gone (no tombstone)'} != {'family': 'silver', 'key': 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', 'kind': 'gone (no tombstone)'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_each_prefix_walks_gone_source_is_named_by_its_family[raw-bucket-s3p-silver/web/f1/20260101T000000000000Z-0a0b0c0d.json-silver]
============================== 1 failed in 1.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_each_prefix_walks_gone_source_is_named_by_its_family[raw-bucket-s3p-silver/web/f1/20260101T000000000000Z-0a0b0c0d.json-silver]
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a gone source is named by its walk's source prefix instead of its family.).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The objects_gone_named assertion fails: the family is 'silver/' instead of 'silver'.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
