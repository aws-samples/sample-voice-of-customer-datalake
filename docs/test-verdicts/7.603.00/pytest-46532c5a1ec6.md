---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_an_erased_tombstone_with_no_time_is_read_without_one
digest: 575fff54a97fa9288d113bd46b2a9fa6558d88788bc68796ce0e16034dc4c92d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_an_erased_tombstone_with_no_time_is_read_without_one
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

an erased tombstone with no deleted_at is read with the text 'None'

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -113,7 +113,7 @@
             found[(platform, str(row['sk']))] = {
                 'pk': str(row['pk']), 'sk': str(row['sk']), 'mode': str(row['mode']),
                 **({'legal_basis': str(row['legal_basis'])} if row.get('legal_basis') else {}),
-                **({'deleted_at': str(row['deleted_at'])} if row.get('deleted_at') else {})}
+                'deleted_at': str(row.get('deleted_at'))}  # voc-eval break
     return found
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py F                    [100%]
voc-datalake/lambda/shared/test/test_gone_labels.py:197: in test_an_erased_tombstone_with_no_time_is_read_without_one
E   AssertionError: assert {('web', 'f1'..._at': 'None'}} == {('web', 'f1'...de': 'erase'}}
E     
E     Differing items:
E     {('web', 'f1'): {'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase', 'deleted_at': 'None'}} != {('web', 'f1'): {'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase'}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_gone_labels.py::test_an_erased_tombstone_with_no_time_is_read_without_one
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An erased tombstone with no time is read without one.
- **Real path.** Drives shared/gone_labels.py's real label and its readers, the tombstones and the runs injected or on moto's DynamoDB, the versions as S3 lists them.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an erased tombstone with no deleted_at is read with the text 'None'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
