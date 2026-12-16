---
item: 7.436.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
```

## Break

In `voc-datalake/scripts/workspaces/migration_objects.py`, `COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/'}` became `COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/', 'memory-imports': 'memory-imports/'}  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -67,7 +67,7 @@
 from shared.ws_repo import has_plain_segments
 
 #: The prefixes the step copies, in the walk's order, each the name of its "family" in the checkpoint and the report.
-COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/'}
+COPY_PREFIXES: Final[Mapping[str, str]] = {'raw': 'raw/', 'silver': 'silver/', 'memory-imports': 'memory-imports/'}  # voc-eval3 break
 #: The keys one listing page reads (ListObjectsV2's own maximum), one page a hold of the migration lock.
 PAGE_KEYS: Final = 1000
 #: The bytes after which a page ends (its next page starting after the last object it read; that object may carry it
```

## Red

```
___ test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:142: in test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
    assert not _keys(deployment.s3, RAW, f'ws/{deployment.ws}/memory-imports/')
E   AssertionError: assert not {'ws/ws_01M9ZBJH45JFTTD7GK4ZB9PE2N/memory-imports/imp_0123abcd.json': 1, 'ws/ws_01M9ZBJH45JFTTD7GK4ZB9PE2N/memory-imports/imp_4567cdef.json': 1}
E    +  where {'ws/ws_01M9ZBJH45JFTTD7GK4ZB9PE2N/memory-imports/imp_0123abcd.json': 1, 'ws/ws_01M9ZBJH45JFTTD7GK4ZB9PE2N/memory-imports/imp_4567cdef.json': 1} = _keys(<botocore.client.S3 object at 0xf19a8e177620>, 'raw-bucket-s3p', 'ws/ws_01M9ZBJH45JFTTD7GK4ZB9PE2N/memory-imports/')
E    +    where <botocore.client.S3 object at 0xf19a8e177620> = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf19a8bca8d50>, meta=<function store_fo...paces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={}, s3=<botocore.client.S3 object at 0xf19a8e177620>).s3
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
============================== 1 failed in 1.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_memory_imports_keeps_its_own_checkpoint_apart_from_the_objects_step
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

A done ``objects`` walk is never walked again, so the new prefix has a step (and a checkpoint) of its own. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.436.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.436.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
