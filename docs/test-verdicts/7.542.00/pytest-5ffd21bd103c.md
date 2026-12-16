---
item: 7.542.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_credentials_clear_is_recorded_before_its_delete[design-tools]
digest: 743d27c6508f24a376ab7dbdf0ed8bde566d5cf517621f7090ad7a01b8736b83
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

M3's delta mirrors a credential the deployment cleared since M2 (the "mirror" decision, 2026-12-10 09:15; TENETS.md D5 and D8: the delta follows a revocation).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_credentials_clear_is_recorded_before_its_delete[design-tools]'
```

## Break

In `voc-datalake/scripts/workspaces/migrate_copy.py`, `return CLEAR, there` became `return NOTHING, there  # voc-eval3 break`. In my scratch tree at train 42's freeze (90e5b3a68, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1514,7 +1514,7 @@
     if not is_ours(store.migration_key(ws, False), there, recorded):
         raise copier.FamilyDiffers(DESIGN_TOOLS)
     if not tokens:
-        return CLEAR, there
+        return NOTHING, there  # voc-eval3 break
     if set(there) - set(tokens):
         raise _SettingsGone(DESIGN_TOOLS)
     return PUT, there
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py:391: in test_a_credentials_clear_is_recorded_before_its_delete
E   Failed: DID NOT RAISE RuntimeError
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py::test_a_credentials_clear_is_recorded_before_its_delete[design-tools]
========================= 1 failed, 1 warning in 1.64s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_mirror.py .      [100%]
========================= 1 passed, 1 warning in 1.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

The delete fails: the pass's record already names the clear (pending), so the step's own trail says what it was about to delete. This case: `design-tools`. Real path: M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py) through the store's real wiring over moto's tables, parameters and secrets, and the delete helpers (shared/plugin_configs.py delete_configs, shared/workspace_credentials.py) over moto; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-c's d4739c64c, voc-lead.md 13:xx), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
