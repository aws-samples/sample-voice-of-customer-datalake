---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_a_folder_the_code_does_not_list_is_counted_never_named[jane-doe]
digest: 757776a22e83c42e9e20d012e31c9e5d8370f4e3f4de65021c215c30dfc29d24
verdict: ACCEPT
evaluator: voc-eval/226
author: voc-mp-d/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-2 of the migration into default: the dry run's families placed by every form the code writes (a sweep holds the forms to the writers), the deployment's quiet judged by every kind of work read from its own table and re-read before quiet is judged (each reading bounded by its cap, never quiet on an old zero), the schedules and state machines named as the stacks name them, the raw and import buckets' prefixes counted by their kinds, and the report a new file its operator alone can read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_a_folder_the_code_does_not_list_is_counted_never_named[jane-doe]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_quiet.py` line 497, one condition changed: `name = top if top in kinds else (HIDDEN_PREFIX if other == UNPLACED else IMPORT_SOURCE)` becomes `name = top if top in kinds else (HIDDEN_PREFIX if not other == UNPLACED else IMPORT_SOURCE`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -494,7 +494,7 @@
         kind = kinds.get(top, other)
         if kind == WORKSPACES:
             continue
-        name = top if top in kinds else (HIDDEN_PREFIX if other == UNPLACED else IMPORT_SOURCE)
+        name = top if top in kinds else (HIDDEN_PREFIX if not other == UNPLACED else IMPORT_SOURCE)
         split = projects_split if top == 'projects/' and top in kinds else None  # the raw bucket's projects/ only
         found = count_versions(s3, bucket, top, kind, max_pages, split)
         for key, entry in found.items():
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_quiet_script.py:687: in test_a_folder_the_code_does_not_list_is_counted_never_named
E   AssertionError: assert ['source folders'] == ['<other prefixes>']
E     
E     At index 0 diff: 'source folders' != '<other prefixes>'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_a_folder_the_code_does_not_list_is_counted_never_named[jane-doe]
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_quiet_script.py .         [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A folder the code does not list is counted never named.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_quiet.py` line 497, one condition changed: `name = top if top in kinds else (HIDDEN_PREFIX if other == UNPLACED else IMPORT_SOURCE)` becomes `name = top if top in kinds else (HIDDEN_PREFIX if not other == UNPLACED else IMPORT_SOURCE`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
