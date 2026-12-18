---
item: 7.509.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_each_engineering_object_whole_under_its_own_folder
digest: b63dddd7df718c9fdd1b3ae095f868e2e26ca153276e9e3b078096f2fd9b8fec
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 227b080bbdb46ed9154653cc253ee8b0c3c85336
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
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

EngineeringSource.objects() answers None, so no engineering object is copied into the zip.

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
_ TestTheEngineeringScopesExport.test_carries_each_engineering_object_whole_under_its_own_folder _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py:128: in test_carries_each_engineering_object_whole_under_its_own_folder
    assert copied == {f'engineering_objects/{key.removeprefix(f"ws/{WS}/")}': body
E   AssertionError: assert {} == {'engineering....md': b'week'}
E     
E     Right contains 2 more items:
E     {'engineering_objects/reports/weekly.md': b'week',
E      'engineering_objects/runs/01JD0000000000000000000001/report.md': b'# Report'
E                                                                       b'\n# Repor'
E                                                                       b't\n# Repo'
E                                                                       b'rt\n'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_each_engineering_object_whole_under_its_own_folder
============================== 1 failed in 1.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::TestTheEngineeringScopesExport::test_carries_each_engineering_object_whole_under_its_own_folder
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

- **Tests the item.** Carries each engineering object whole under its own folder.
- **Real path.** The real workspace delete's sweeps, export and the retention worker's engineering phases (lambda/jobs/workspace_delete, workspace_export, retention; lambda/api's delete routes) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (engineeringSource.objects() answers None, so no engineering object is copied into the zip), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 36 as 7.509.00 (at ec9a1890a, tree cb4199ab), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.509.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 44 (at 3fe4e1720) as 7.509.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.509.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree fac0c80e at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 04:45 split of 7.614.00's first commit (227b080bb).
