---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_copies_are_defaults_rows_to_m1
digest: f9ee56fe66866e9f10791c5b63674dda7d71ed671915c3009c3a021c4d36997b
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

3h-M2's copy of the deployment's prioritization board into default: its rows, ballots, scoring setup and legacy scores.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_copies_are_defaults_rows_to_m1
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
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:159: in test_the_copies_are_defaults_rows_to_m1
    assert defaults_rows_to_m1(script, 'voc-aggregates', _copies(deployment))
E   AssertionError: assert False
E    +  where False = defaults_rows_to_m1(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, 'voc-aggregates', {('WS#ws_01M9JFJY34KWXTB1TQEWXMXGYJ#PRIORITIZATION', 'BALLOT#row_proj_1_default#anon:b0a1'): {'pk': 'WS#ws_01M9JFJY34K...GYJ#PRIORITIZATION', 'sk': 'ROW#row_proj_1_default', 'row_id': 'row_proj_1_default', 'project_id': 'proj_1', ...}, ...})
E    +    where {('WS#ws_01M9JFJY34KWXTB1TQEWXMXGYJ#PRIORITIZATION', 'BALLOT#row_proj_1_default#anon:b0a1'): {'pk': 'WS#ws_01M9JFJY34K...GYJ#PRIORITIZATION', 'sk': 'ROW#row_proj_1_default', 'row_id': 'row_proj_1_default', 'project_id': 'proj_1', ...}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfb1d72585850>, meta=<function store_fo...XMXGYJ', workspaces=dynamodb.Table(name='voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}))
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,617+0000","service":"test-shared","workspace_id":"ws_01M9JFJY34KWXTB1TQEWXMXGYJ"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_the_copies_are_defaults_rows_to_m1
============================== 1 failed in 0.87s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.97s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.99s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]

============================== 1 passed in 0.90s ===============================
```

## Reasons

`test_the_copies_are_defaults_rows_to_m1`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
