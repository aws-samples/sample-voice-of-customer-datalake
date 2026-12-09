---
item: 7.495.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
digest: a92668b6aca1bffb552de8f8b8f937c0e11455d652f595e33644d729bddc9459
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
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

The test file run on this break; its section, red at its own assertion:

```
______________ test_an_ask_partition_with_no_id_refuses_the_step _______________
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:158: in test_an_ask_partition_with_no_id_refuses_the_step
    assert (report.get('status'), report.get('reason'), report.get('family')) == (
E   AssertionError: assert ('ready', None, None) == ('refused', '...icipant_asks')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_an_ask_partition_with_no_id_refuses_the_step
========================= 1 failed, 8 passed in 1.70s ==========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.79s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.89s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.83s ===============================
```

## Reasons

A row of ``ASK#`` with no id names no partition default's index can list (participants_index_key's refusal): copied, it would be one default's hard delete never finds, so the step refuses, named, nothing written. Real path: the workspace delete's token sweep (jobs/workspace_delete/sweeps.py) and M2's participant-asks copy step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as plumbing: each test red on an isolating break of the rule it holds; written here, at the frozen sha.
