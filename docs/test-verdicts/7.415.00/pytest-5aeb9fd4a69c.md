---
item: 7.415.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_raw_walk_keeps_its_own_names
digest: 4284a26a8e07dbcbdcef27df484e4ec5cfe7f0b19ed4c3bc47a9b5916bf4472b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: f260f3b6c
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, E2, rebuilt on the current object copy: M2's engineering-objects step copies the engineering workspace bucket's ws/default/… objects to default's ws/{d}/… in the same bucket.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_raw_walk_keeps_its_own_names
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The engineering walk's checkpoint and digests are kept under another store name.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2080,7 +2080,7 @@
 #: 3g3-c Option A, M2's engineering objects (E2): the step, its walked store's name in its checkpoint and digest
 #: records, the bucket as M1 names it (migration_quiet.py ``BLOCKER_BUCKETS``), and its one family (the prefix).
 ENGINEERING_OBJECTS: Final = 'engineering-objects'
-ENGINEERING_OBJECTS_STORE: Final = 'eng-workspace-bucket'
+ENGINEERING_OBJECTS_STORE: Final = 'eng-bucket'
 ENGINEERING_BUCKET: Final = 'engineering workspace'
 ENGINEERING_FAMILY: Final = 'engineering'
 #: The step's bucket is one the deployment may leave out and has not (-c engineeringAgents=true off): nothing to
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py:399: in test_the_raw_walk_keeps_its_own_names
E   AssertionError: assert ('engineering...ault/'}, None) == ('engineering...ault/'}, None)
E     
E     At index 1 diff: 'eng-bucket' != 'eng-workspace-bucket'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_the_raw_walk_keeps_its_own_names
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 1.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The raw walk keeps its own names.
- **Real path.** The real operator step (`migrate_copy.py`'s engineering objects plan) and its engine (`migration_engineering_objects.py`, `migration_objects.py`), loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the engineering walk's checkpoint and digests are kept under another store name), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.415.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.415.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
