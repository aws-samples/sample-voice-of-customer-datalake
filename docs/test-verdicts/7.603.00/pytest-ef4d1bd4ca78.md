---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

The tombstone's deleted_at is never read by the bound (it reads another field), so no tombstone covers a copy.

```diff
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -119,1 +119,1 @@
-    deleted = aware_time(cover.get('deleted_at'))
+    deleted = aware_time(cover.get('deleted'))  # voc-eval break
```

## Red

```
_ test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone _
<scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py:138: in test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
    assert report.get('objects_gone_named') == [{'family': 'raw', 'key': RAW_TWO, 'kind': NO_TOMBSTONE},
E   AssertionError: assert [{'family': '... tombstone)'}] == [{'family': '...d': 'erased'}]
E     
E     At index 1 diff: {'family': 'silver', 'key': 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', 'kind': 'gone (no tombstone)'} != {'family': 'silver', 'key': 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', 'kind': 'erased'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
============================== 1 failed in 1.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

## Reasons

- **Tests the item.** A gone source an erasure tombstoned is named erased one with none gone no tombstone.
- **Real path.** Drives shared/gone_labels.py's real label and its readers, the tombstones and the runs injected or on moto's DynamoDB, the versions as S3 lists them.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the bound reads another field than the tombstone's deleted_at, so no tombstone covers a copy), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
- **Refitted** by voc-eval2/1 at a6d0f373d: the Break above is the earlier one's rule on train 62's landing fixes (the docstring around the line changed, so only the changed line is kept); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 07:49 call (train 62's landing fixes).
