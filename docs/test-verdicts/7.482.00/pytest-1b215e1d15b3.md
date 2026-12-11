---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_defaults_stores_read_the_copied_ask
digest: 039f2393b2cb5103be394033ce390dce558c5dbaba34f12455daf092573f3146
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M2 copies the deployment's asks into default: each ask's partition, its recipients and their mirrors land on default's workspace form (7.482.00), each partition listed in default's index first, and p…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_defaults_stores_read_the_copied_ask
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

the asks' transform strips the trailing '?' from subject

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1731,6 +1731,8 @@
     if index is not None and str(index).split('#', 2)[-1] != ASKS_LISTING_INDEX:
         raise copier.ItemRefused('participant_asks', UNKNOWN_LISTING_INDEX)
     _listed_or_refused('voc-participants', 'participant_asks', item)
+    if 'subject' in item:  # voc-eval break
+        item['subject'] = str(item['subject']).rstrip('?')  # voc-eval break
     return item
 
 
```

## Red

```
___________________ test_defaults_stores_read_the_copied_ask ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:113: in test_defaults_stores_read_the_copied_ask
    assert ask['subject'] == 'How did it go?'
E   AssertionError: assert 'How did it go' == 'How did it go?'
E     
E     - How did it go?
E     ?              -
E     + How did it go
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_defaults_stores_read_the_copied_ask
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_defaults_stores_read_the_copied_ask
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **Tests the item.** Defaults stores read the copied ask.
- **Real path.** The real M2 copy step (scripts/workspaces/migrate_copy.py with migration_families.py and migration_copy.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the asks' transform strips the trailing '?' from subject), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval (its 09:06): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.482.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
