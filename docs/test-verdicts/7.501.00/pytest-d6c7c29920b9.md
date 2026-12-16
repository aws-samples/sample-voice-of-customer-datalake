---
item: 7.501.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
digest: 82a8779b269aec5a7251bbf42e138875ec93d21bc306d16b0b9abef9fd7850c1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3384,6 +3384,8 @@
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:347: in test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
E   AssertionError: assert ('refused', 'delta_not_built') == ('refused', 'default_taken')
E     
E     At index 1 diff: 'delta_not_built' != 'default_taken'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations
========================= 1 failed, 1 warning in 0.99s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_delta_refuses_memory_imports_once_default_is_no_longer_the_migrations`: as its name says. Real path: M2's and M3's prefix steps (scripts/workspaces/migrate_copy.py, memory-imports and import-processed) over moto's buckets; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38 changed the code around the Break (B5's STEPPED entry, 7.522.00's import-processed delta, 7.523.00 and 7.524.00's GONE_APPLIED and gone_verdict); the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
