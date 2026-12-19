---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_tombstone_covers_only_a_copy_made_before_its_time[after]
digest: 9bb098e9d9cd95eac1a4aeb36266c2bb6b307329e6ea78842d32acfa6cff86e5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_gone_labels.py::test_tombstone_covers_only_a_copy_made_before_its_time[after]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

A tombstone covers only a copy made after it.

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -119,7 +119,7 @@
     bounds a run by its start: a copy made after the erasure is not that erasure's). False when either time is
     unknown (no versions read, an undated one, a tombstone with no time, or one with no offset)."""
     deleted = aware_time(cover.get('deleted_at'))
-    return deleted is not None and copied is not None and deleted > copied
+    return deleted is not None and copied is not None and deleted < copied  # voc-eval break
 
 
 @dataclass(frozen=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py F                    [100%]
voc-datalake/lambda/shared/test/test_gone_labels.py:312: in test_tombstone_covers_only_a_copy_made_before_its_time
E   AssertionError: assert False is True
E    +  where False = tombstone_covers({'deleted_at': '2026-11-20T00:00:00+00:00'}, datetime.datetime(2026, 11, 2, 9, 0, tzinfo=datetime.timezone.utc))
FAILED voc-datalake/lambda/shared/test/test_gone_labels.py::test_tombstone_covers_only_a_copy_made_before_its_time[after]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** Tombstone covers only a copy made before its time.
- **Real path.** Drives shared/gone_labels.py's real label and its readers, the tombstones and the runs injected or on moto's DynamoDB, the versions as S3 lists them.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a tombstone covers only a copy made after it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
