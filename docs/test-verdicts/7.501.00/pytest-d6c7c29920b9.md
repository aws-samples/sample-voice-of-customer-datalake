---
item: 7.501.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
digest: 99555fc12cf92aa4cef49b487653cb40a64384822e6fb1e0d9e04931ab033cc8
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3: M3's delta for the `memory-imports` step; import-processed still refused there, its reason written.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
```

## Break

(Refitted to the code as it is now, the same rule: NO_DELTA_PREFIX_STEPS is gone (7.522.00: every object step runs in M3's delta); the break still makes the delta refuse memory-imports before any read, the refusal put back in the object step.) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `NO_DELTA_PREFIX_STEPS: Final = frozenset({PROCESSED_PLAN.step})` became `NO_DELTA_PREFIX_STEPS: Final = frozenset({MEMORY_IMPORTS_PLAN.step, PROCESSED_PLAN.step})  # voc-eval3 break`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 3d66a151f..ff4ea5e27 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2974,6 +2974,8 @@ def import_processed_step(store: Store, dry_run: Callable[[], Mapping[str, Any]]
 def _object_step(plan: ObjectPlan, store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool,
                  holder: str, now: Callable[[], datetime], max_pages: int) -> dict[str, Any]:
     report = Reporter(plan.step, apply, now)
+    if store.delta and plan.step == MEMORY_IMPORTS_PLAN.step:  # voc-eval3 break
+        return report(m1.REFUSED, reason=DELTA_NOT_BUILT)
     found = _own_default_ready(store, report, dry_run)
     if not isinstance(found, str):
         return found
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations _
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:347: in test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
    assert (report['status'], report.get('reason')) == ('refused', 'default_taken')  # the opening check's own
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ('refused', 'delta_not_built') == ('refused', 'default_taken')
E     
E     At index 1 diff: 'delta_not_built' != 'default_taken'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-11 12:00:00,558+0000","service":"test-shared","workspace_id":"ws_01M9JFJY1A2DVPC0H65F1AK1BZ"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
============================== 1 failed in 0.77s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.74s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.71s ===============================
```

## Reasons

`test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations`: as its name says. Real path: M2's and M3's prefix steps (scripts/workspaces/migrate_copy.py, memory-imports and import-processed) over moto's buckets; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
