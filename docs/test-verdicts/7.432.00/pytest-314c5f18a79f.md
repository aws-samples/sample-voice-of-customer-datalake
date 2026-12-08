---
item: 7.432.00
test: voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_refusal_names_a_plain_sort_key
digest: 794b4b18bdcf38dfe9909f7e69677e7a393123aa477643a42f21fd6ef9c85dba
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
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

M1's refusal on Radar's settings rows other than its own names their sort keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_refusal_names_a_plain_sort_key
```

## Break

In `voc-datalake/scripts/workspaces/migrate_default.py`, `f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data{_sort_keys_shown(entry)})'` became `f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data)'  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
index 2553a4f2e..470ce8bd6 100644
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -776,7 +776,7 @@ def family_checks(counts: Mapping[str, families.FamilyCount] | None, why: str) -
     placed = ('every row placed' if not unplaced else 'forms no family claims: ' + ', '.join(
         f"{name.split(':', 2)[1]} {name.split(':', 2)[2]} ({entry.rows} rows)" for name, entry in unplaced.items()))
     forms = ('none' if not blocked else 'rows of families with no workspace form or no M2 step yet: ' + ', '.join(
-        f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data{_sort_keys_shown(entry)})'
+        f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data)'  # voc-eval3 break
         for name, entry in blocked.items()))
     return [Check(0, 'families_placed', not unplaced, placed),
             Check(2, 'families_have_workspace_forms', not blocked, forms)]
```

## Red

The test file run on this break; its section, red at its own assertion:

```
___________________ test_the_refusal_names_a_plain_sort_key ____________________
voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py:37: in test_the_refusal_names_a_plain_sort_key
    assert check.detail.endswith("radar_settings_other (2 rows, 0 may hold a person's data; sort keys: legacy, "
E   assert False
E    +  where False = <built-in method endswith of str object at 0xefa0fa3aa3d0>("radar_settings_other (2 rows, 0 may hold a person's data; sort keys: legacy, legacy_2)")
E    +    where <built-in method endswith of str object at 0xefa0fa3aa3d0> = "rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data)".endswith
E    +      where "rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data)" = Check(precondition=2, name='families_have_workspace_forms', passed=False, detail="rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data)").detail

FAILED voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_refusal_names_a_plain_sort_key
========================= 8 failed, 2 passed in 0.44s ==========================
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

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py . [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

`test_the_refusal_names_a_plain_sort_key`: as its name says. Real path: M1's own script (scripts/workspaces/migrate_default.py, its families check and report block over migration_families.py's forms) on rows as voc-radar holds them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
