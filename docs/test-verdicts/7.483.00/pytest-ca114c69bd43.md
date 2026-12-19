---
item: 7.483.00
test: voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_a_mark_naming_another_workspace_than_defaults_raises_whatever_its_status
digest: 4155a8c17fd40cf44a6279a37a9086fedde784eb92ebd36dbbff64c6f139a180
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over: under the freeze, a mark naming another workspace than the slug guard's default stops a deployment erasure, named, instead of letting it miss default's copies (7.505.00's review…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_a_mark_naming_another_workspace_than_defaults_raises_whatever_its_status
```

## Break

In `voc-datalake/lambda/shared/platform_workspaces.py`, `if marked is not None and marked != default:` became `if False:  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/platform_workspaces.py b/voc-datalake/lambda/shared/platform_workspaces.py
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -263,7 +263,7 @@
     ``migrating_default`` and the retention worker's reverse reach (jobs/retention/handler.py ``_as_the_deployment``).
     One strongly consistent GetItem; a failed read raises."""
     marked = mark_names(table)
-    if marked is not None and marked != default:
+    if False:  # voc-eval3 break
         raise MalformedMark('the mark names no default the slug guard holds')
     return marked == default
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard.py F           [100%]
voc-datalake/lambda/shared/test/test_migration_mark_guard.py:41: in test_a_mark_naming_another_workspace_than_defaults_raises_whatever_its_status
E   Failed: DID NOT RAISE MalformedMark
FAILED voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_a_mark_naming_another_workspace_than_defaults_raises_whatever_its_status
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `platform_workspaces.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_mark_guard.py .           [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

## Reasons

`test_a_mark_naming_another_workspace_than_defaults_raises_whatever_its_status`: as its name says. Real path: the strict mark reader (shared/migration_mark.py ``mark_names``, shared/platform_workspaces.py ``migrating_default`` and ``marks_the_default``) on moto's voc-workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
