---
item: 7.531.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_folder_past_the_cap_is_refused_before_any_owner_is_read
digest: 07d9202716f3a18f7f45be6367d69735d62e346f2a0a86faaf2ec01ea25d2986
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, M3's delta for company personas (7.559.00, landed as 7.531.00; voc-lead's 09:36 12-09 (3)): a gone persona's avatars' copies
go first, then its row, as the deployment's own persona delete sweeps its folder; every key in default's avatars folder
of the persona (at most 100) is judged by its newest version's owner stamp, all read before the first delete: stamped
as the library's (or markers alone) deleted with every version and recorded contentless, another project's or none
kept; a refused HEAD stops M3 by name; a gone `META` or a malformed persona row stops M3; M3 never reads or touches the
deployment's own objects for personas. With f949d4a93's delta test world built from the walk.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_folder_past_the_cap_is_refused_before_any_owner_is_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The folder's cap is off by one: one copy more than MAX_AVATAR_COPIES passes. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -426,1 +426,1 @@
-        if len(newest) > MAX_AVATAR_COPIES:
+        if len(newest) > MAX_AVATAR_COPIES + 1:
```

## Red

```
________ test_a_folder_past_the_cap_is_refused_before_any_owner_is_read ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py:321: in test_a_folder_past_the_cap_is_refused_before_any_owner_is_read
    assert (refused.value.reason, s3.heads) == ('too_many_avatars', 0)
E   AssertionError: assert ('avatar_owner_refused', 1) == ('too_many_avatars', 0)
E     
E     At index 0 diff: 'avatar_owner_refused' != 'too_many_avatars'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_folder_past_the_cap_is_refused_before_any_owner_is_read
============================== 1 failed in 1.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_folder_past_the_cap_is_refused_before_any_owner_is_read
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **tests_item**: With the cap at 1, per_a's folder of 2 copies refuses too_many_avatars before any HEAD.
- **real_path**: the migration copy's own delta-gone step for the company personas (`scripts/workspaces/migrate_copy.py`) and its object reads and deletes (`scripts/workspaces/migration_row_objects.py`), on moto with a versioned bucket; for the delta world's own test, `lambda/shared/test/delta_world.py`.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
