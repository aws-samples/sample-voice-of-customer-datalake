---
item: 7.396.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
digest: 08bdb6140a3064472ab6434e56d2854c97c1b2ad0f870a4628d439aaf86f3894
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, part 2 (E1): M2's engineering step copies the engineering agents' rows into default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A copy already there, equal to its source, is counted as copied again.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -246,7 +246,7 @@
         if there is None:
             raise FamilyDiffers(family)
         if canonical(there) == canonical(copied):
-            counts.already += 1
+            counts.copied += 1
         elif _ours(there, copied):
             counts.changed += 1  # the source changed after an earlier run copied it: M3's delta copies it again
         else:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py:145: in test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
E   AssertionError: assert {'engineering...'changed': 0}} == {'engineering...'changed': 0}}
E     
E     Differing items:
E     {'engineering': {'read': 8, 'copied': 8, 'already': 0, 'changed': 0}} != {'engineering': {'read': 8, 'copied': 0, 'already': 8, 'changed': 0}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A walk redone without its checkpoint writes nothing twice.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py engineering`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a copy already there, equal to its source, is counted as copied again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.396.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
