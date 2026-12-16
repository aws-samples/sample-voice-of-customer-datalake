---
item: 7.369.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]
digest: e4eae9de98d13c8a4e66115ed41129c25b8567ca3598bf9a7dc141bd5a93225d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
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
@@ -2068,7 +2068,6 @@
 def conversations_item(item: dict[str, Any]) -> dict[str, Any]:
     """A conversation's row as the keys' rewrite left it, but a ``USER#`` with no sub (no listing key) refuses
     (``unlisted_partition``)."""
-    _listed_or_refused('voc-conversations', 'conversations', item)
     return item
 
 
```

## Red

```
____________ test_a_partition_with_no_owner_refuses_the_step[False] ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:168: in test_a_partition_with_no_owner_refuses_the_step
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unlisted_partition',
E   AssertionError: assert ('refused', '...onversations') == ('refused', '...onversations')
E     
E     At index 1 diff: 'owner_not_member' != 'unlisted_partition'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]
============================== 1 failed in 1.22s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_partition_with_no_owner_refuses_the_step[False]
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **Tests the item.** A partition with no owner refuses the step.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine migration_copy.py and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, counts and refusal codes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a USER# partition with no sub is not refused by its own rule), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/238 on voc-lead's train 9 as 7.369.00 (at f926448db, tree 72706d64), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/239 on voc-lead's train 9 (at 0173aaf69): its landing fix (a jscpd clone between the conversations and memory copy tests) changed this file, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the files as they are now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.369.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.369.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.369.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.369.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
