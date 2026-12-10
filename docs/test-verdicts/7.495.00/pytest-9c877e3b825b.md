---
item: 7.495.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
digest: 9e783d941e6800d25637bd40007517d2368ee9e494202ef36863bb2751834691
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: ecf475a6b9eed8a5a65f6e4417f2c42d4dfe362c
tree: 4bba21eed95d3a62f8bb4655ec2d07238d9102fa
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
@@ -1476,7 +1476,7 @@
 def _listed_or_refused(table: str, family: str, item: dict[str, Any]) -> None:
     source = {'pk': item[copier.MIGRATED_FROM]['pk']}
     ws = str(item['pk']).split('#', 2)[1]
-    if copier.listing_of(table, family, source, ws) is None:
+    if False:  # voc-eval3 break
         raise copier.ItemRefused(family, UNLISTED_PARTITION)
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_an_ask_partition_with_no_id_refuses_the_step _______________
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:166: in test_an_ask_partition_with_no_id_refuses_the_step
    assert (report.get('status'), report.get('reason'), report.get('family')) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...icipant_asks')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-10 12:00:00,665+0000","service":"test-shared","workspace_id":"ws_01M9FX674NFMMXB4FK2MER31QY"}
------------------------------ Captured log call -------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
============================== 1 failed in 0.90s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.78s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.77s ===============================
```

## Reasons

A row of ``ASK#`` with no id names no partition default's index can list (participants_index_key's refusal): copied, it would be one default's hard delete never finds, so the step refuses, named, nothing written. Real path: the workspace delete's token sweep (jobs/workspace_delete/sweeps.py) and M2's participant-asks copy step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the rule it holds; written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
