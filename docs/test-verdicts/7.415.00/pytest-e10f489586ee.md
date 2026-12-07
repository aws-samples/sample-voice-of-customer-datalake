---
item: 7.415.00
test: voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_the_steps_target_refuses_a_key_outside_the_old_scope
digest: 50155ce103c3db3e4f28d232e66b68d6faf1a28db028a309053e5a5ef479aa14
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_the_steps_target_refuses_a_key_outside_the_old_scope
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

A key outside the old scope is copied at its own key, not refused.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2087,7 +2087,7 @@
     not under the old scope."""
     moved = eng_objects.moved_key(key, ws)
     if moved is None:
-        raise ValueError('only ws/default/ objects are moved')
+        return key
     return moved
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_engineering_objects.py F  [100%]
voc-datalake/lambda/shared/test/test_migration_engineering_objects.py:43: in test_the_steps_target_refuses_a_key_outside_the_old_scope
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/shared/test/test_migration_engineering_objects.py::test_the_steps_target_refuses_a_key_outside_the_old_scope
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_engineering_objects.py .  [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_engineering_objects.py .  [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_engineering_objects.py .  [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The steps target refuses a key outside the old scope.
- **Real path.** The real operator step (`migrate_copy.py`'s engineering objects plan) and its engine (`migration_engineering_objects.py`, `migration_objects.py`), loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a key outside the old scope is copied at its own key, not refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.415.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
