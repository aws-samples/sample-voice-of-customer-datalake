---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
digest: 82a8779b269aec5a7251bbf42e138875ec93d21bc306d16b0b9abef9fd7850c1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h/author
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

3h-M2's two S3 prefixes with no step: migrate_copy.py memory-imports copies the raw data bucket's import pages and import-processed the import bucket's archived files into default, so M1 no longer re…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
```

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) In `voc-datalake/scripts/workspaces/migrate_copy.py`, `IMPORT_PROCESSED: import_processed_step, DELTA_GONE: delta_gone_step}` became `IMPORT_PROCESSED: memory_imports_step, DELTA_GONE: delta_gone_step}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8444b0e83..b6cbc6c6f 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4873,7 +4873,7 @@
                     **{step: copy_step(step) for step in COPY_STEPS}, PLUGINS: plugins_step,
                     DESIGN_TOOLS: design_tools_step, RADAR_EXA: radar_exa_step, OBJECTS: objects_step,
                     ENGINEERING_OBJECTS: engineering_objects_step, MEMORY_IMPORTS: memory_imports_step,
-                    IMPORT_PROCESSED: import_processed_step, DELTA_GONE: delta_gone_step}
+                    IMPORT_PROCESSED: memory_imports_step, DELTA_GONE: delta_gone_step}  # voc-eval3 break
 #: The steps that walk pages, given the operator's ``--max-pages``.
 PAGED_STEPS: Final = frozenset({*COPY_STEPS, OBJECTS, ENGINEERING_OBJECTS, MEMORY_IMPORTS, IMPORT_PROCESSED,
                                 DELTA_GONE})
```

## Red

```
__ test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:154: in test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
    assert report['families'] == {'processed': {'read': 1, 'copied': 1, 'already': 0, 'changed': 0}}
E   AssertionError: assert {'memory-impo...'changed': 0}} == {'processed':...'changed': 0}}
E     
E     Left contains 1 more item:
E     {'memory-imports': {'already': 0, 'changed': 0, 'copied': 2, 'read': 2}}
E     Right contains 1 more item:
E     {'processed': {'already': 0, 'changed': 0, 'copied': 1, 'read': 1}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.30s ===============================
```

## Reasons

`test_each_processed_file_is_copied_where_defaults_import_list_looks_for_it`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (5 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
