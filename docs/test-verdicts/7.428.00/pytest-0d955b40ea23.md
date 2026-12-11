---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_the_copies_are_defaults_rows_to_m1
digest: 48c260e968869a376605b10f7963d447b47e07d020fa47311b78f13bfe515405
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

3h-M2's copy of the deployment's agents and workflows into default (their runs stay a blocker until 3g3-r).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_the_copies_are_defaults_rows_to_m1
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `if WORKSPACE_KEY.match(pk) or (table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk)):` became `if table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk):  # voc-eval3 break: a workspace's row placed`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 60113dcbd..43e8f41cf 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -348,7 +348,7 @@ def classify(table: str, pk: str, sk: str = '', owners: Mapping[str, object] | N
     """The form a row of ``table`` is, the most specific match; None for a workspace's row (its key, or the owner
     attribute its form names holding a workspace id); an unplaced Form else (an owner attribute holding anything but
     a workspace id too: a row its readers refuse, never the deployment's)."""
-    if WORKSPACE_KEY.match(pk) or (table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk)):
+    if table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk):  # voc-eval3 break: a workspace's row placed
         return None
     matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]
     if not matches:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________________ test_the_copies_are_defaults_rows_to_m1 ____________________
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:186: in test_the_copies_are_defaults_rows_to_m1
    assert defaults_rows_to_m1(script, TABLE, _copies(deployment))
E   AssertionError: assert False
E    +  where False = defaults_rows_to_m1(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, 'voc-agents', {('WS#ws_01M9JFJY16E1JHVG2CSZ3NJ81R#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...789ab', 'migrated_from': {'pk': 'AGENT#ag_0123456789ab'}, 'migrated_at': '2026-12-11T12:00:00.593618+00:00', ...}, ...})
E    +    where {('WS#ws_01M9JFJY16E1JHVG2CSZ3NJ81R#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...789ab', 'migrated_from': {'pk': 'AGENT#ag_0123456789ab'}, 'migrated_at': '2026-12-11T12:00:00.593618+00:00', ...}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfaa5e688f480>, meta=<function store_fo...rkspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={'voc-agents': dynamodb.Table(name='voc-agents')}))
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,553+0000","service":"test-shared","workspace_id":"ws_01M9JFJY16E1JHVG2CSZ3NJ81R"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_the_copies_are_defaults_rows_to_m1
============================== 1 failed in 0.76s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

`test_the_copies_are_defaults_rows_to_m1`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
