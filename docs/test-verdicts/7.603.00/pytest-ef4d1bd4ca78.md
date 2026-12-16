---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
digest: 45f3377a8b87f7cafcc01ceec271acbb923cc7c14ef7c48665ef9e3b955e77a0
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

The tombstone's deleted_at is never read by the bound (it reads another field), so no tombstone covers a copy.

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -122,7 +122,7 @@
     (``newest_version``): only when its ``deleted_at`` is after it (rule A's time bound, voc-lead's 14:16, as rule B
     bounds a run by its start: a copy made after the erasure is not that erasure's). False when either time is
     unknown (no versions read, an undated one, a tombstone with no time, or one with no offset)."""
-    deleted = aware_time(cover.get('deleted_at'))
+    deleted = aware_time(cover.get('deleted'))  # voc-eval break
     return deleted is not None and copied is not None and deleted > copied
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_objects_gone.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_objects_gone.py:106: in test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
E   AssertionError: assert [{'family': '... tombstone)'}] == [{'family': '...d': 'erased'}]
E     
E     At index 1 diff: {'family': 'silver', 'key': 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', 'kind': 'gone (no tombstone)'} != {'family': 'silver', 'key': 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json', 'kind': 'erased'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_objects_gone.py::test_a_gone_source_an_erasure_tombstoned_is_named_erased_one_with_none_gone_no_tombstone
========================= 1 failed, 1 warning in 1.19s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_objects_gone.py .         [100%]
========================= 1 passed, 1 warning in 1.15s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_objects_gone.py .         [100%]
========================= 1 passed, 1 warning in 1.13s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_objects_gone.py .         [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A gone source an erasure tombstoned is named erased one with none gone no tombstone.
- **Real path.** Drives shared/gone_labels.py's real label and its readers, the tombstones and the runs injected or on moto's DynamoDB, the versions as S3 lists them.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the bound reads another field than the tombstone's deleted_at, so no tombstone covers a copy), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
