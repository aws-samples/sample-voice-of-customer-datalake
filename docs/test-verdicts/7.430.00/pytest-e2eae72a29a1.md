---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
digest: a8e3dbb7710d19841df33abcf7d2c6ef91d247df3e79cf2ede20f7d31e291bf3
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition _
voc-datalake/lambda/shared/test/test_migration_copy.py:276: in test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
    with pytest.raises(TypeError, match='names no family'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE TypeError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
============================== 1 failed in 0.35s ===============================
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

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]

============================== 1 passed in 0.33s ===============================
```

## Reasons

``FamilyRefused``: a rules module's ``Refused`` gives its reason only, the family from ``of``; a subclass that forgets ``of`` is a TypeError where it is defined, never a refusal of the family ``''``. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
