---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_step_runs_after_the_design_tools_and_before_the_objects
digest: 64b291a0669630b281b46ecad90848e3da3a7747ca138f1510bd8bdc47bb312a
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

A workspace's own Radar Exa key (the owner's decision of 2026-12-08, option B, with A as the stopgap): each
workspace's admins store and remove its own key, only its scans use it, and the migration copies the deployment's key
into `default`'s. Before this release a workspace kept no key (its key routes answered 409) and its scans never used
Exa.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_step_runs_after_the_design_tools_and_before_the_objects
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The radar-exa step is ordered after the objects step. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4871,7 +4871,7 @@
 #: Each step's run, by its name on the command line.
 STEP_RUNS: Final = {CREATE_DEFAULT: create_default_step, MEMBERS: members_step,
                     **{step: copy_step(step) for step in COPY_STEPS}, PLUGINS: plugins_step,
-                    DESIGN_TOOLS: design_tools_step, RADAR_EXA: radar_exa_step, OBJECTS: objects_step,
+                    DESIGN_TOOLS: design_tools_step, OBJECTS: objects_step, RADAR_EXA: radar_exa_step,
                     ENGINEERING_OBJECTS: engineering_objects_step, MEMORY_IMPORTS: memory_imports_step,
                     IMPORT_PROCESSED: import_processed_step, DELTA_GONE: delta_gone_step}
 #: The steps that walk pages, given the operator's ``--max-pages``.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py:200: in test_the_step_runs_after_the_design_tools_and_before_the_objects
E   AssertionError: assert 32 < 31
E    +  where 32 = <built-in method index of list object at 0xf57361794f00>('radar-exa')
E    +    where <built-in method index of list object at 0xf57361794f00> = ['create-default', 'members', 'runs', 'settings', 'forms', 'objectives', ...].index
E    +  and   31 = <built-in method index of list object at 0xf57361794f00>('objects')
E    +    where <built-in method index of list object at 0xf57361794f00> = ['create-default', 'members', 'runs', 'settings', 'forms', 'objectives', ...].index
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_step_runs_after_the_design_tools_and_before_the_objects
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py .         [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py .         [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: STEP_RUNS orders design-tools < radar-exa < objects.
- **real_path**: the item's own production code (`scripts/workspaces/migrate_copy.py`), driven by `lambda/shared/test/test_migrate_copy_radar_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
