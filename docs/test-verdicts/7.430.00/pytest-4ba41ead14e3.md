---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST]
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

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py` `_forms`, every form of the `radar` family built with `personal` false (`personal and family != 'radar'`), so M1 reads the Radar's rows as no one's. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte. (The gate reads a `*_forms(...)` line as a comment, so the break is on `_forms`' own return.)

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 60113dcbd..4e40bb552 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -91,7 +91,7 @@ class Form:
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys)
+    return tuple(Form(table, key, family, kind, personal and family != 'radar', sk, owner) for key in keys)  # voc-eval3 break
 
 
 _AGG, _PRJ = 'voc-aggregates', 'voc-projects'
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST] ________
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:230: in test_every_form_of_the_family_is_personal_to_m1
    assert (form.family, form.kind, form.personal) == ('radar', script.m1.families.MOVES, True)
E   AssertionError: assert ('radar', 'moves', False) == ('radar', 'moves', True)
E     
E     At index 2 diff: False != True
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_every_form_of_the_family_is_personal_to_m1[RADARSCAN-LAST]
======================== 6 failed, 117 passed in 20.90s ========================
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

============================== 1 passed in 0.41s ===============================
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

============================== 1 passed in 0.44s ===============================
```

## Reasons

A scan's ``LAST`` names who asked for it (``requested_by``), the settings rows their ``updated_by``: M1 places every Radar form as personal, the mark the D5 check reads (migration_families.py). This case: `RADARSCAN-LAST`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
