---
item: 7.495.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
digest: 4345b6c165e6f06cfe1f89457e72ed01edd74c0e5fe6f3a032f33dca3271c2f1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The reviews' follow-ups to the participant asks (train 31's 7.480.00 to 7.482.00, working 7.483.00 to 7.485.00).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `if copier.listing_of(table, family, source, ws) is None:` became `if False:  # voc-eval3 break`. In my scratch tree at train 33's frozen sha (418943abe) with the landing fix staged (tree 1dfa6384, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1582,7 +1582,7 @@
 def _listed_or_refused(table: str, family: str, item: dict[str, Any]) -> None:
     source = {'pk': item[copier.MIGRATED_FROM]['pk']}
     ws = str(item['pk']).split('#', 2)[1]
-    if copier.listing_of(table, family, source, ws) is None:
+    if False:  # voc-eval3 break
         raise copier.ItemRefused(family, UNLISTED_PARTITION)
 
 
```

## Red

```
______________ test_an_ask_partition_with_no_id_refuses_the_step _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:167: in test_an_ask_partition_with_no_id_refuses_the_step
    assert (report.get('status'), report.get('reason'), report.get('family')) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...icipant_asks')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
============================== 1 failed in 0.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.81s ===============================
```

## Reasons

A row of ``ASK#`` with no id names no partition default's index can list (participants_index_key's refusal): copied, it would be one default's hard delete never finds, so the step refuses, named, nothing written. Real path: the workspace delete's token sweep (jobs/workspace_delete/sweeps.py) and M2's participant-asks copy step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the rule it holds; written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.495.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
