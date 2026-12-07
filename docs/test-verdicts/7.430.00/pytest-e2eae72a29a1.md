---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
digest: 1384359dd1791808cb41801accf9ce0dbf8670b776ad7447811e7d2946dc988d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
```

## Break

In `voc-datalake/scripts/workspaces/migration_copy.py`, `if not cls.of:` became `if False:  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index e55e6c537..1b1787096 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -348,7 +348,7 @@ class FamilyRefused(ItemRefused):
 
     def __init_subclass__(cls, **kwargs: Any) -> None:
         super().__init_subclass__(**kwargs)
-        if not cls.of:
+        if False:  # voc-eval3 break
             raise TypeError(f'{cls.__qualname__} names no family (of)')
 
     def __init__(self, reason: str) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition _
voc-datalake/lambda/shared/test/test_migration_copy.py:276: in test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
    with pytest.raises(TypeError, match='names no family'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE TypeError

FAILED voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
======================== 1 failed, 122 passed in 20.06s ========================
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

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.47s ===============================
```

## Reasons

``FamilyRefused``: a rules module's ``Refused`` gives its reason only, the family from ``of``; a subclass that forgets ``of`` is a TypeError where it is defined, never a refusal of the family ``''``. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
