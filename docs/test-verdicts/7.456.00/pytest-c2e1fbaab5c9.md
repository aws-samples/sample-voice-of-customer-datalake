---
item: 7.456.00
test: voc-datalake/lambda/shared/test/test_category_access_workspace.py::test_a_workspaces_row_applies_there_and_never_in_another
digest: 6518376b5c2e955dfe3a0719ea12cd380d31d2ac7c6b17725fd1b1101adff63f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k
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

A person's category access is each workspace's own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_category_access_workspace.py::test_a_workspaces_row_applies_there_and_never_in_another
```

## Break

In `voc-datalake/lambda/shared/category_gate.py`, `row = read_access_row(aggregates_table, caller.subject, workspace=workspace)` became `row = read_access_row(aggregates_table, caller.subject, workspace=None)  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/category_gate.py b/voc-datalake/lambda/shared/category_gate.py
--- a/voc-datalake/lambda/shared/category_gate.py
+++ b/voc-datalake/lambda/shared/category_gate.py
@@ -104,7 +104,7 @@
     if aggregates_table is None:
         # Fail closed: an unconfigured deployment cannot prove the row is absent.
         raise ServiceError('Could not verify category access. Please retry.')
-    row = read_access_row(aggregates_table, caller.subject, workspace=workspace)
+    row = read_access_row(aggregates_table, caller.subject, workspace=None)  # voc-eval3 break
     # The categories config (cached up to 5 min by shared.api) is read only when
     # owner grants can matter, so an owner change reaches readers within that TTL.
     config = (
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_category_access_workspace.py F      [100%]
voc-datalake/lambda/shared/test/test_category_access_workspace.py:56: in test_a_workspaces_row_applies_there_and_never_in_another
E   AssertionError: assert (True, frozenset()) == (False, froze...{'delivery'}))
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_category_access_workspace.py::test_a_workspaces_row_applies_there_and_never_in_another
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `category_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_category_access_workspace.py .      [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_category_access_workspace.py .      [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_category_access_workspace.py .      [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

## Reasons

`test_a_workspaces_row_applies_there_and_never_in_another`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
