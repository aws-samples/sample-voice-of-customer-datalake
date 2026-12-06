---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
digest: 78458b4af62c7dd6c808e69650fdcab08fd608b3bde640c125f9dcba8c3a808c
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

Slice 3h-M2g1 of the migration into default: the erasure's reach to default's object copies, built before the copy that makes them (docs/multi-workspace.md, M2).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

A whole-source erasure never sweeps its folders' copies.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -722,7 +722,7 @@
                 if retention.holds_files(walk.s3, RAW_DATA_BUCKET, copied):
                     note_review_file(walk.run, copied)
             elif copied is not None:
-                prefixes.append(copied)
+                pass
     for prefix in prefixes:
         handed_over = _sweep_prefix(walk, prefix)
         if handed_over is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:191: in test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
E   AssertionError: assert {'ws/ws_01M95...op/s1/v.json'} == {'ws/ws_01M95...op/s1/v.json'}
E     
E     Extra items in the left set:
E     'ws/ws_01M95KKATKFHK25ZD0GX3YA4Q2/silver/web/gone/20260101T000000000000Z-0a0b0c0d.json'
E     'ws/ws_01M95KKATKFHK25ZD0GX3YA4Q2/raw/web/2026/01/01/gone.json'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_a_whole_source_erasure_sweeps_the_copies_of_its_folders_only
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A whole source erasure sweeps the copies of its folders only.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a whole-source erasure never sweeps its folders' copies), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
