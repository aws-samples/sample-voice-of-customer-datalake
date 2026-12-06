---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]
digest: eeab74a7e01c6249f52e7894784b6abe6d01979a10a1fcf8838148de2c27a8b3
verdict: ACCEPT
evaluator: voc-eval/238
author: voc-mp-j/author
sha: f926448db
tree: 72706d64348afb92514d4d21b027380eda0b4823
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
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:173: in test_a_partition_with_no_owner_refuses_the_step
E   AssertionError: assert ('refused', '...onversations') == ('refused', '...onversations')
E     
E     At index 1 diff: 'owner_not_member' != 'unlisted_partition'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.80s =========================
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
