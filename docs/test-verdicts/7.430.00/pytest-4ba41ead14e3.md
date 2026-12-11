---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST]
digest: 173c8854adebb13794c5ad827b6d22bbbb1cbe73bf17c42a96f052d010112eb7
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

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)` became `return tuple(Form(table, key, family, kind, personal and family != 'radar', sk, owner, names_sort_key) for key in keys)  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 2def8c89a..bbfd44b23 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -94,7 +94,7 @@ class Form:
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None, names_sort_key: bool = False) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)
+    return tuple(Form(table, key, family, kind, personal and family != 'radar', sk, owner, names_sort_key) for key in keys)  # voc-eval3 break
 
 
 #: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST] ________
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:230: in test_every_form_of_the_family_is_personal_to_m1
    assert (form.family, form.kind, form.personal) == ('radar', script.m1.families.MOVES, True)
E   AssertionError: assert ('radar', 'moves', False) == ('radar', 'moves', True)
E     
E     At index 2 diff: False != True
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST]
============================== 1 failed in 0.49s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

A scan's ``LAST`` names who asked for it (``requested_by``), the settings rows their ``updated_by``: M1 places every Radar form as personal, the mark the D5 check reads (migration_families.py). This case: `RADARSCAN-LAST`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
