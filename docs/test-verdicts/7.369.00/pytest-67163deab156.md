---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
digest: fff65372976554d45642d2a730d352066b1ce1d641b67fe118a2b0c5cdd04311
verdict: ACCEPT
evaluator: voc-eval/239
author: voc-mp-j/author
sha: 0173aaf69
tree: f84d04f7bd6ae70d03d8942703bd07c049e36745
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the conversations (#4 of the M2 split).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 9's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f926448db.

## Break

A rerun meeting an equal copy counts it as changed, not as already there.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -226,7 +226,7 @@
         there = existing(copied)
         if there is None:
             raise FamilyDiffers(family)
-        if canonical(there) == canonical(copied):
+        if False:
             counts.already += 1
         elif _ours(there, copied):
             counts.changed += 1  # the source changed after an earlier run copied it: M3's delta copies it again
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py F     [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:180: in test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
E   AssertionError: assert {'read': 3, '...nged': 3, ...} == {'read': 3, '...nged': 0, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'already': 0} != {'already': 3}
E     {'changed': 3} != {'changed': 0}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_walk_redone_without_its_checkpoint_writes_nothing_twice
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A walk redone without its checkpoint writes nothing twice.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine migration_copy.py and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, counts and refusal codes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a rerun meeting an equal copy counts it as changed, not as already there), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/238 on voc-lead's train 9 as 7.369.00 (at f926448db, tree 72706d64), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/239 on voc-lead's train 9 (at 0173aaf69): its landing fix (a jscpd clone between the conversations and memory copy tests) changed this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
