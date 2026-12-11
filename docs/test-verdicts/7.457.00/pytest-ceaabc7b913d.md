---
item: 7.457.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_the_step_is_registered_and_m1_places_the_family_as_moving
digest: e2c089563c5ce491187f38de1ba48d0fe758673feb10dc9f3b6b4b720c733a8c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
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

category_access's M2 step: default takes a copy of the deployment's category restrictions (the owner's choice (a)).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_the_step_is_registered_and_m1_places_the_family_as_moving
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `'feedback_forms', 'prototype_pins', 'user_contexts', 'board', 'email_intake',; 'category_access')` became `'feedback_forms', 'prototype_pins', 'user_contexts', 'board', 'email_intake')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index db45b3fcf..0298d9664 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -313,8 +313,7 @@ FORMS: Final[tuple[Form, ...]] = (
 #: and a step walks one. M1 cannot read that table (migrate_copy.py imports migrate_default.py), so a test on M2's
 #: side (test_migrate_copy_script.py) holds the two equal. A step's own commit adds its pair here.
 _AGG_STEPPED: Final = ('source_runs', 'scraper_runs', 'import_runs', 'circuits', 'web_review_methods', 'settings',
-                       'feedback_forms', 'prototype_pins', 'user_contexts', 'board', 'email_intake',
-                       'category_access')
+                       'feedback_forms', 'prototype_pins', 'user_contexts', 'board', 'email_intake')  # voc-eval3 break
 STEPPED: Final = frozenset({
     *(('voc-aggregates', family) for family in _AGG_STEPPED), ('voc-participants', 'participants'),
     ('voc-memory', 'memory'), ('voc-conversations', 'conversations'), ('voc-watermarks', 'watermarks'),
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_the_step_is_registered_and_m1_places_the_family_as_moving ________
voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py:49: in test_the_step_is_registered_and_m1_places_the_family_as_moving
    assert (form.kind, ('voc-aggregates', 'category_access') in families.STEPPED) == (families.MOVES, True)
E   AssertionError: assert ('moves', False) == ('moves', True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py::test_the_step_is_registered_and_m1_places_the_family_as_moving
============================== 1 failed in 0.40s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py .   [100%]

============================== 1 passed in 0.37s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py .   [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_category_access.py .   [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

`test_the_step_is_registered_and_m1_places_the_family_as_moving`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
