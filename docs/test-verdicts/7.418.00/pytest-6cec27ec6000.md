---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_family_swept_as_another_is_swept_by_that_familys_builder
digest: a40bc6b12bd24b9dc58b578e62ba28c3f3eb15c7c3399ea73de28b18b97c581e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 78db8383a
tree: fec66c024745b916069af4747e3ebaeb56e71661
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
@@ -1187,7 +1187,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1941: in test_each_family_swept_as_another_is_swept_by_that_familys_builder
E   assert 'project_partitions(COMPANY_PERSONAS_CONTAINER' in 'def _library_page(ctx: Context, here: Mapping[str, Any], index: int) -> Batch:\n    """The workspace\'s company perso...dex], index, pointers_of=None)\n    return Batch([], {\'todo\': [], \'part\': 0, \'start\': None, _LIBRARY: True})\n\n'
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_family_swept_as_another_is_swept_by_that_familys_builder
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
