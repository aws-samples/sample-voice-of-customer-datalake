---
item: 7.509.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_each_engineering_object_whole_under_its_own_folder
digest: 6d6a28cd93dbfe289e6a012b12bbb7e96bda8a0a0bc40775e15f8a874fd8fdef
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ec9a1890a
tree: cb4199ab3404c268806ffe626a5d501fda623411
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 4: the engineering scope's workspace (default's) is deleted, exported and erased with its engineering data.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_each_engineering_object_whole_under_its_own_folder
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 36's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec9a1890a.

## Break

EngineeringSource.objects() answers None, so no engineering object is copied into the zip

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/engineering.py b/voc-datalake/lambda/jobs/workspace_export/engineering.py
--- a/voc-datalake/lambda/jobs/workspace_export/engineering.py
+++ b/voc-datalake/lambda/jobs/workspace_export/engineering.py
@@ -107,7 +107,7 @@
     def objects(self) -> WorkspaceObjects | None:
         """voc-eng-workspace's view of the workspace's folder, whose objects the handler copies into the zip
         (``engineering_objects``); None, and no call sent, when this export does not read the engineering data."""
-        return self._objects if self.exported() else None
+        return None  # voc-eval break
 
     def page(self, entity: str, cursor: Mapping[str, Any]) -> Page:
         """One page of the ``engineering`` rows; nothing, and no call sent, when this export does not read the
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py F     [100%]
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py:128: in test_carries_each_engineering_object_whole_under_its_own_folder
E   AssertionError: assert {} == {'engineering....md': b'week'}
E     
E     Right contains 2 more items:
E     {'engineering_objects/reports/weekly.md': b'week',
E      'engineering_objects/runs/01JD0000000000000000000001/report.md': b'# Report'
E                                                                       b'\n# Repor'
E                                                                       b't\n# Repo'
E                                                                       b'rt\n'}
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_each_engineering_object_whole_under_its_own_folder
```

## Green

After `engineering.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py .     [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Carries each engineering object whole under its own folder.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (engineeringSource.objects() answers None, so no engineering object is copied into the zip), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
