---
item: 7.495.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
digest: cd321c574692fe6db7ebcfb7373ec3fadf6aa384b0e73f35354db90536f5a84b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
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
@@ -1913,7 +1913,7 @@
 def _listed_or_refused(table: str, family: str, item: dict[str, Any]) -> None:
     source = {'pk': item[copier.MIGRATED_FROM]['pk']}
     ws = str(item['pk']).split('#', 2)[1]
-    if copier.listing_of(table, family, source, ws) is None:
+    if False:  # voc-eval3 break
         raise copier.ItemRefused(family, UNLISTED_PARTITION)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:167: in test_an_ask_partition_with_no_id_refuses_the_step
E   AssertionError: assert ('ready', None, None) == ('refused', '...icipant_asks')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
========================= 1 failed, 1 warning in 1.02s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.08s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A row of ``ASK#`` with no id names no partition default's index can list (participants_index_key's refusal): copied, it would be one default's hard delete never finds, so the step refuses, named, nothing written. Real path: the workspace delete's token sweep (jobs/workspace_delete/sweeps.py) and M2's participant-asks copy step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the rule it holds; written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.495.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
