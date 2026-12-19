---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_each_kind_of_work_alone_running_or_not_read_refuses[jobs]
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

Slice 3h-M1b-2 of the migration into default: the dry run's families placed by every form the code writes (a sweep holds the forms to the writers), the deployment's quiet judged by every kind of work read from its own table and re-read before quiet is judged (each reading bounded by its cap, never quiet on an old zero), the schedules and state machines named as the stacks name them, the raw and import buckets' prefixes counted by their kinds, and the report a new file its operator alone can read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_each_kind_of_work_alone_running_or_not_read_refuses[jobs]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_quiet.py` line 84, one condition changed: `parts = ([f'running: {", ".join(busy)}'] if busy else []) + ([f'not read: {", ".join(unrea` becomes `parts = ([f'running: {", ".join(busy)}'] if busy else []) + ([f'not read: {", ".join(unrea`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -103,7 +103,7 @@
     busy = [f'{kind}: {counts[kind]}' for kind in WORK if counts.get(kind)]
     if not unread and not busy:
         return True, 'nothing of the deployment runs (' + ', '.join(f'{kind} 0' for kind in WORK) + ')'
-    parts = ([f'running: {", ".join(busy)}'] if busy else []) + ([f'not read: {", ".join(unread)}'] if unread else [])
+    parts = ([f'running: {", ".join(busy)}'] if busy else []) + ([f'not read: {", ".join(unread)}'] if not unread else [])
     return False, '; '.join(parts)
 
 
```

## Red

```
________ test_each_kind_of_work_alone_running_or_not_read_refuses[jobs] ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py:58: in test_each_kind_of_work_alone_running_or_not_read_refuses
    assert quiet.work_verdict({**zeros, kind: 1}) == (False, f'running: {kind}: 1')
E   AssertionError: assert (False, 'runn...; not read: ') == (False, 'running: jobs: 1')
E     
E     At index 1 diff: 'running: jobs: 1; not read: ' != 'running: jobs: 1'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_each_kind_of_work_alone_running_or_not_read_refuses[jobs]
============================== 1 failed in 1.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_script.py::test_each_kind_of_work_alone_running_or_not_read_refuses[jobs]
============================== 1 passed in 1.43s ===============================
```

```
============================== 1 passed in 1.41s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

## Reasons

- **Tests the item.** Each kind of work alone running or not read refuses.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_quiet.py` line 84, one condition changed: `parts = ([f'running: {", ".join(busy)}'] if busy else []) + ([f'not read: {", ".join(unrea` becomes `parts = ([f'running: {", ".join(busy)}'] if busy else []) + ([f'not read: {", ".join(unrea`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.306.00, for its own evaluator (voc-eval3), which kept only the wave: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.306.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.306.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.306.00, taken for voc-eval/248 (voc-lead's 20:24 and the 20:27 split, which gave voc-eval2 the moved entries of 7.577.00's test files): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
