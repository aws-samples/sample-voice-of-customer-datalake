---
item: 7.427.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_the_copies_are_defaults_rows_to_m1
digest: a45fafcb0e878f53a1fc0a2b25399ef88494a331c763d9633d596bfa185dd373
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: f260f3b6c263efdb50dd476d1c767639204ccf8d
tree: cca153431ac931ec58d47cdef2107e3df106acd8
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the deployment's Radar into default: its scan, each brand's scan state and release timeline, and the settings a workspace has of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_the_copies_are_defaults_rows_to_m1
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

The test file run on this break; its section, red at its own assertion:

```
___________________ test_the_copies_are_defaults_rows_to_m1 ____________________
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:189: in test_the_copies_are_defaults_rows_to_m1
    assert defaults_rows_to_m1(script, TABLE, _copies(deployment))
E   AssertionError: assert False
E    +  where False = defaults_rows_to_m1(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, 'voc-radar', {('WS#ws_01M98605H43VFRKY9NH45TY927#RADARSCAN', 'LAST'): {'pk': 'WS#ws_01M98605H43VFRKY9NH45TY927#RADARSCAN', 'sk': 'L...NH45TY927#RADARSCAN#acme', 'migrated_from': {'pk': 'RADARSCAN#acme'}, 'migrated_at': '2026-12-07T12:00:00+00:00'}, ...})
E    +    where {('WS#ws_01M98605H43VFRKY9NH45TY927#RADARSCAN', 'LAST'): {'pk': 'WS#ws_01M98605H43VFRKY9NH45TY927#RADARSCAN', 'sk': 'L...NH45TY927#RADARSCAN#acme', 'migrated_from': {'pk': 'RADARSCAN#acme'}, 'migrated_at': '2026-12-07T12:00:00+00:00'}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf0b187bf3950>, meta=<function store_fo...workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={'voc-radar': dynamodb.Table(name='voc-radar')}))

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_the_copies_are_defaults_rows_to_m1
======================== 3 failed, 120 passed in 19.38s ========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.72s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.74s ===============================
```

## Reasons

`test_the_copies_are_defaults_rows_to_m1`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
