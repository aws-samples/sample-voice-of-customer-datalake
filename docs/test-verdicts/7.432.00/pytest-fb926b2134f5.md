---
item: 7.432.00
test: voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com]
digest: ee5ed88e4a059296fd0801c05ec087dc61c90016f22474ccf3ec8422122a23bf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k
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

M1's refusal on Radar's settings rows other than its own names their sort keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `PLAIN_SORT_KEY: Final = re.compile(r'[a-z][a-z0-9_]{0,31}')` became `PLAIN_SORT_KEY: Final = re.compile(r'.{0,40}')  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 2def8c89a..b1c43ec60 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -100,7 +100,7 @@ def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = Fals
 #: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
 #: case, digits and ``_``, at most 32 characters. Any other shape may be content (an address, a name), so it is only
 #: counted (a lower-case name could still pass: the shape is the line, for rows no code writes).
-PLAIN_SORT_KEY: Final = re.compile(r'[a-z][a-z0-9_]{0,31}')
+PLAIN_SORT_KEY: Final = re.compile(r'.{0,40}')  # voc-eval3 break
 #: Where a sort key that is not plain is counted (``FamilyCount.sort_keys``).
 NOT_PLAIN: Final = ''
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com] _
voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py:45: in test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown
    assert detail.endswith("(2 rows, 0 may hold a person's data; sort keys: legacy, 1 not a plain name)")
E   assert False
E    +  where False = <built-in method endswith of str object at 0xe77686bec6b0>("(2 rows, 0 may hold a person's data; sort keys: legacy, 1 not a plain name)")
E    +    where <built-in method endswith of str object at 0xe77686bec6b0> = "rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data; sort keys: jane@example.com, legacy)".endswith
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown[jane@example.com]
============================== 1 failed in 0.43s ===============================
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

============================== 1 passed in 0.39s ===============================
```

## Reasons

`test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown`: as its name says. This case: `jane@example.com`. Real path: M1's own script (scripts/workspaces/migrate_default.py, its families check and report block over migration_families.py's forms) on rows as voc-radar holds them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
