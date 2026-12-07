---
item: 7.411.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold]
digest: 4c6685635eb681d56e814420f61be3f421d1f92933280ddc53b36f87e81ca767
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the documents library (the voc-projects wave, P4): its items, slug guards, count and passages into default, each item's objects under ws/{d}/library/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_library.py`, `raise Refused(ORPHAN_LIBRARY_CHUNKS if passage else ITEM_GONE)` became `raise Refused('voc_eval3_wrong_reason')`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_library.py b/voc-datalake/scripts/workspaces/migration_library.py
index a45b18194..47417048a 100644
--- a/voc-datalake/scripts/workspaces/migration_library.py
+++ b/voc-datalake/scripts/workspaces/migration_library.py
@@ -171,7 +171,7 @@ def check_row(row: Mapping[str, Any], items: Mapping[str, Mapping[str, Any]], no
     if passage and not sk.startswith(CHUNK_SK_PREFIX):
         raise Refused(UNKNOWN_LIBRARY_ROW)
     if item_id not in items:
-        raise Refused(ORPHAN_LIBRARY_CHUNKS if passage else ITEM_GONE)
+        raise Refused('voc_eval3_wrong_reason')
     item = items[item_id]
     if in_flight(item, now):
         raise Refused(ITEM_IN_FLIGHT)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold] _
voc-datalake/lambda/shared/test/test_migrate_copy_library.py:315: in test_a_row_default_s_delete_could_not_reach_refuses_the_step
    assert (report['status'], report['reason'], report['family']) == ('refused', reason, 'library')
E   AssertionError: assert ('refused', '...n', 'library') == ('refused', '...s', 'library')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'orphan_library_chunks'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_library.py::test_a_row_default_s_delete_could_not_reach_refuses_the_step[True-passages-of-an-item-the-library-does-not-hold]
======================== 3 failed, 54 passed in 11.25s =========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.77s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_library.py .           [100%]

============================== 1 passed in 0.73s ===============================
```

## Reasons

`test_a_row_default_s_delete_could_not_reach_refuses_the_step`: as its name says. This case: `True-passages-of-an-item-the-library-does-not-hold`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
