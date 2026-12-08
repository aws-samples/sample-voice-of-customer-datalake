---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_family_swept_as_another_is_swept_by_that_familys_builder
digest: 88bd702a242807ef3d23bed586617bdaffed2b89d571cce92a128160f7b07ade
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The voc-projects wave: M2's company-personas step copies the deployment's company persona library into default, with each persona's avatar.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_family_swept_as_another_is_swept_by_that_familys_builder
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

The workspace delete's sweep walks another container than the persona library's.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1199,7 +1199,7 @@
     """The workspace's company persona library (shared/company_personas.py ``COMPANY_PERSONAS_CONTAINER``: its META
     and its personas, written by a promote or a library job in the workspace, 7.31.00): every partition
     ``project_partitions`` names for it, page by page, like a project's; it has no id claim and no registry row."""
-    partitions = project_partitions(COMPANY_PERSONAS_CONTAINER, workspace=ctx.scope)
+    partitions = project_partitions('company_persona', workspace=ctx.scope)
     if index < len(partitions):
         return _partition_page(ctx, here, partitions[index], index, pointers_of=None)
     return Batch([], {'todo': [], 'part': 0, 'start': None, _LIBRARY: True})
```

## Red

```
______ test_each_family_swept_as_another_is_swept_by_that_familys_builder ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:1949: in test_each_family_swept_as_another_is_swept_by_that_familys_builder
    assert 'project_partitions(COMPANY_PERSONAS_CONTAINER' in library[:library.index('\ndef ', 1)]
E   assert 'project_partitions(COMPANY_PERSONAS_CONTAINER' in 'def _library_page(ctx: Context, here: Mapping[str, Any], index: int) -> Batch:\n    """The workspace\'s company perso...dex], index, pointers_of=None)\n    return Batch([], {\'todo\': [], \'part\': 0, \'start\': None, _LIBRARY: True})\n\n'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_family_swept_as_another_is_swept_by_that_familys_builder
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_family_swept_as_another_is_swept_by_that_familys_builder
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** Each family swept as another is swept by that familys builder.
- **Real path.** The real operator step (`migrate_copy.py`'s company_personas step, `migration_library.py`, the row-object path) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (the workspace delete's sweep walks another container than the persona library's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.418.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 24 (at 78db8383a) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 27 (at a38210c7d) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree fd6b0120 at f8fa1920e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.418.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
