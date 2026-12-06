---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 9's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f926448db.

## Break

A USER# partition with no sub is not refused by its own rule.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -832,7 +832,6 @@
 def conversations_item(item: dict[str, Any]) -> dict[str, Any]:
     """A conversation's row as the keys' rewrite left it, but a ``USER#`` with no sub (no listing key) refuses
     (``unlisted_partition``)."""
-    _listed_or_refused('voc-conversations', 'conversations', item)
     return item
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py F     [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:169: in test_a_partition_with_no_owner_refuses_the_step
E   AssertionError: assert ('refused', '...onversations') == ('refused', '...onversations')
E     
E     At index 1 diff: 'owner_not_member' != 'unlisted_partition'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A partition with no owner refuses the step.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine migration_copy.py and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, counts and refusal codes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a USER# partition with no sub is not refused by its own rule), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/238 on voc-lead's train 9 as 7.369.00 (at f926448db, tree 72706d64), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/239 on voc-lead's train 9 (at 0173aaf69): its landing fix (a jscpd clone between the conversations and memory copy tests) changed this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
