---
item: 7.502.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
digest: 9e783d941e6800d25637bd40007517d2368ee9e494202ef36863bb2751834691
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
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

3h-M3: M3's delta deletes an ask's copies its sender or an administrator deleted since M2 (voc-lead's 23:48, agreed with voc-mp-b at 02:31).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
```

## Break

(Refitted to the code as it is now, the same rule: GONE_APPLIED gained feedback_forms and library (7.523.00, 7.524.00); the break still takes participant_asks out of it.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',; 'participant_asks'})` became `GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs'})  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 3d66a151f..ef24829d5 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3255,7 +3255,7 @@ GONE_EXPIRE: Final = 'expire'
 #: removes the objects before the rows and answers 503 on any version refused, so a gone row means gone objects;
 #: an object whose source still has a version is refused all the same (``source_still_there``).
 GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',
-                                 'participant_asks', 'feedback_forms', 'library'})
+                                 'feedback_forms', 'library'})  # voc-eval3 break
 #: The expiring families whose source expires on its ``ttl`` (shared/import_runs.py: a legacy run's 90 days): a gone
 #: source whose copy has no ``ttl`` is no expiry, so it stops M3 (counted ``{family}#no_ttl``).
 EXPIRES_BY_TTL: Final = frozenset({'import_runs'})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_____ test_a_persons_partition_left_with_nothing_has_its_index_row_dropped _____
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:245: in test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
    assert {f'ASK#{ASK_ID}', f'PERSON#{PERSON_ID}'}.isdisjoint(_index(walked))
E   AssertionError: assert False
E    +  where False = <built-in method isdisjoint of set object at 0xfcb787f5bae0>({'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'})
E    +    where <built-in method isdisjoint of set object at 0xfcb787f5bae0> = {'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'}.isdisjoint
E    +    and   {'ASK#ask_0123456789abcdef', 'PERSON#per_0123456789abcdef'} = _index(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfcb78c803e20>, meta=<function store_fo...'), 'voc-participants': dynamodb.Table(name='voc-participants')}, participants=dynamodb.Table(name='voc-participants')))
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-10 12:00:00,613+0000","service":"test-shared","workspace_id":"ws_01M9FX6731Z8M3NDEGW39N53G0"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_persons_partition_left_with_nothing_has_its_index_row_dropped
============================== 1 failed in 0.85s ===============================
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

============================== 1 passed in 1.02s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.88s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.90s ===============================
```

## Reasons

Without the person's copy, the mirror was all of their partition in default: its index row goes too. Real path: M3's delta-gone step and M2's participant-asks step (scripts/workspaces/migrate_copy.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
