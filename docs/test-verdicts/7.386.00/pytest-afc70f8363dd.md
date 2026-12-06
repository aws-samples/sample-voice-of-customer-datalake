---
item: 7.386.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_migrating_default_is_read_once_a_phase
digest: d1f027b1546a45cf46b651c287e458e8f3412f3f2675d9da4baec99a4ba4b808
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-d/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_migrating_default_is_read_once_a_phase
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 14's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 98abe1c11.

## Break

The migrating default is read twice a phase, not once.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -619,7 +619,7 @@
     if walk.filters is None:
         # An owed-only run's phases are ``registries`` and ``lineage`` (``_phases``): never a store's.
         raise RuntimeError(f'a run that replays owed lineage only scanned {store}')
-    copy = _migration_copy(walk)
+    copy = _migration_copy(walk) and _migration_copy(walk)
     # The copy only when one migrates: a filter built for one store alone (no copy to reach) is called as it was.
     condition = walk.filters(store) if copy is None else walk.filters(store, copy=copy)
     table, run = walk.tables[store], walk.run
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py:491: in test_the_migrating_default_is_read_once_a_phase
E   AssertionError: assert 4 == 2
E    +  where 4 = <MagicMock id='260982083123056'>.call_count
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py::test_the_migrating_default_is_read_once_a_phase
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_migration_object_copies.py . [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The migrating default is read once a phase.
- **Real path.** The real retention worker (`lambda/jobs/retention/handler.py`, its copies and the shared retention rules) driven through its handler over moto's DynamoDB and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the migrating default is read twice a phase, not once), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/243 on voc-lead's train 14 as 7.386.00 (at 98abe1c11, tree 4e627c84), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.386.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
