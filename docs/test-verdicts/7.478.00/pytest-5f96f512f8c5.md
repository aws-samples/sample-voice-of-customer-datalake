---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_lock_held_or_an_erasure_waiting_stops_it_by_name_before_any_delete[True-False-migration_lock]
digest: 734b0790de37dc05c64982aef4cdaaf28a46aac466097110b1b8bf0f8c15474e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, option C part 2 (the owner's 12-08 decision; voc-lead's 18:46 (b)): `expire_processed.py
expire-processed [--apply]` deletes each of default's processed copies on its source's own date (90 days, at the next
day's midnight UTC). Opening checks by name before any write; each copy judged by a HEAD (due, waiting, unstamped,
malformed); a due copy deleted as the bucket's rule deletes (a delete marker, only while the version read is current,
an upload landed in between never hidden), under one hold of the migration lock per page with a due copy; each delete's
contentless record pending before and deleted or changed after; a refusal or an AWS fault stops by name with its
counts; a completed apply settles the records a stop left pending as `not_current`; an applied run recorded with its
operator.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_lock_held_or_an_erasure_waiting_stops_it_by_name_before_any_delete[True-False-migration_lock]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The page's deletes run before the lock is taken. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -270,7 +270,8 @@
-    try:
-        lock.take_lock(holder)
-    except migration_lock.MigrationLockHeld:
-        return stop(m1.REFUSED, reason=m2.MIGRATION_LOCK)
-    stopped: dict[str, Any] | None = None
-    try:
-        work()
+    stopped: dict[str, Any] | None = None
+    try:
+        work()
+        lock.take_lock(holder)
+    except migration_lock.MigrationLockHeld:
+        return stop(m1.REFUSED, reason=m2.MIGRATION_LOCK)
+    try:
+        pass
```

## Red

```
_ test_the_lock_held_or_an_erasure_waiting_stops_it_by_name_before_any_delete[True-False-migration_lock] _
<scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py:224: in test_the_lock_held_or_an_erasure_waiting_stops_it_by_name_before_any_delete
    assert (report['status'], report['reason'], report['processed']['expired']) == ('refused', reason, 0)
E   AssertionError: assert ('refused', '...tion_lock', 1) == ('refused', '...tion_lock', 0)
E     
E     At index 2 diff: 1 != 0
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_lock_held_or_an_erasure_waiting_stops_it_by_name_before_any_delete[True-False-migration_lock]
============================== 1 failed in 0.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_the_lock_held_or_an_erasure_waiting_stops_it_by_name_before_any_delete[True-False-migration_lock]
============================== 1 passed in 4.73s ===============================
```

```
============================== 1 passed in 2.66s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

## Reasons

- **tests_item**: with the lock held by another the run is refused `migration_lock`, no delete and no record.
- **real_path**: option C part 2's own command (`scripts/workspaces/expire_processed.py` `expire_processed_step`) on its injected store of fakes, as the runner calls it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
