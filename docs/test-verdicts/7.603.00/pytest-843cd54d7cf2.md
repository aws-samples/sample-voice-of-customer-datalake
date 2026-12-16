---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_stale_tombstone_under_a_later_run_leaves_the_copy_to_the_run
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_stale_tombstone_under_a_later_run_leaves_the_copy_to_the_run
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

a key whose tombstone is too old for it is never offered to rule B

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -202,8 +202,8 @@
 
     def kind(item: Mapping[str, str]) -> str:
         tombstone = covered.get(labels[(item['family'], item['key'])])
-        if tombstone is not None and tombstone_covers(tombstone, copied(item['key'])):
-            return ERASED
+        if tombstone is not None:  # voc-eval break
+            return ERASED if tombstone_covers(tombstone, copied(item['key'])) else NO_TOMBSTONE
         if item['family'] not in LABELLED:
             return NO_TOMBSTONE
         if not whole:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py F                    [100%]
voc-datalake/lambda/shared/test/test_gone_labels.py:289: in test_a_stale_tombstone_under_a_later_run_leaves_the_copy_to_the_run
E   AssertionError: assert 'gone (no tombstone)' == 'erased'
E     
E     - erased
E     + gone (no tombstone)
FAILED voc-datalake/lambda/shared/test/test_gone_labels.py::test_a_stale_tombstone_under_a_later_run_leaves_the_copy_to_the_run
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_gone_labels.py .                    [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stale tombstone under a later run leaves the copy to the run.
- **Real path.** Drives shared/gone_labels.py's real label and its readers, the tombstones and the runs injected or on moto's DynamoDB, the versions as S3 lists them.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a key whose tombstone is too old for it is never offered to rule B), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
