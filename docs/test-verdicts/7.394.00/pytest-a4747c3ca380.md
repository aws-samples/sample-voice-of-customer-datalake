---
item: 7.394.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_import_buckets_source_folders_are_kept_together_and_processed_moves
digest: 5365112726f0e02e82586f2713f992d8e39345ecb99fdc27f125d190dded5ca6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

M1's precondition 2 refuses a family M2 has no step for (voc-mp-e's finding 1, a trust gap, D5).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_import_buckets_source_folders_are_kept_together_and_processed_moves
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A prefix of any kind, not only `moves`, is refused as waiting for a step.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -588,7 +588,7 @@
 
 def awaiting_step(name: str, kind: str) -> bool:
     """Whether a prefix placed ``moves`` has no M2 step to copy its objects yet (``STEPPED_PREFIXES``)."""
-    return kind == MOVES and name not in STEPPED_PREFIXES
+    return name not in STEPPED_PREFIXES
 #: The import bucket: ``processed/`` moves, ``ws/`` is the workspaces'; any other top-level folder is a source's
 #: (``<source>/<file>``), kept where it is (its waiting files are quiescence's: ``import_files_waiting``).
 IMPORT_PREFIXES: Final[Mapping[str, str]] = {'processed/': MOVES, 'ws/': WORKSPACES}
```

## Red

```
_ test_the_import_buckets_source_folders_are_kept_together_and_processed_moves _
<scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py:616: in test_the_import_buckets_source_folders_are_kept_together_and_processed_moves
    assert quiet.prefixes_verdict(named)[0] is True
E   assert False is True
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_import_buckets_source_folders_are_kept_together_and_processed_moves
============================== 1 failed in 1.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_the_import_buckets_source_folders_are_kept_together_and_processed_moves
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

## Reasons

- **Tests the item.** The import buckets source folders are kept together and processed moves.
- **Real path.** The real dry run's checks (`scripts/workspaces/migrate_default.py`, `migration_families.py`, `migration_quiet.py`) and M2's step table, loaded by path; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a prefix of any kind, not only `moves`, is refused as waiting for a step), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.394.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.394.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.394.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.394.00, taken for voc-eval/248 (voc-lead's 20:24 and the 20:27 split, which gave voc-eval2 the moved entries of 7.577.00's test files): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
