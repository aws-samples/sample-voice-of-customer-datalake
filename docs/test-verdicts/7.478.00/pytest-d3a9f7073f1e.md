---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_completed_apply_settles_an_open_record_under_its_own_hold
digest: 543f499201a3bc7327ffaea5c9f44e5d26c793310624a3005ede61caa811a241
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M4, option C part 2 (the owner's 12-08 decision; voc-lead's 18:46 (b)): `expire_processed.py
expire-processed [--apply]` deletes each of default's processed copies on its source's own date; a completed apply
settles each record a stop left open under one hold of the migration lock, its key's versions read under it (as 7.485.01
made it).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_completed_apply_settles_an_open_record_under_its_own_hold
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The settle's reads and writes run before its hold is taken. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -340,7 +340,8 @@
             if state == expiry.UNRESOLVED:
                 unresolved.append(unresolved_record(row))
 
-    stopped = _held(store.lock, holder, work, lock, stop)
+    work()
+    stopped = _held(store.lock, holder, lambda: None, lock, stop)
     if stopped is None and unresolved:
         return stop(m1.REFUSED, reason=SETTLE_UNRESOLVED, unresolved_records=unresolved)
     return stopped
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py F               [100%]
voc-datalake/lambda/shared/test/test_expire_processed.py:324: in test_a_completed_apply_settles_an_open_record_under_its_own_hold
E   AssertionError: assert [('key_names'...n-m4-abc123')] == [('key_names'...n-m4-abc123')]
E     
E     At index 1 diff: ('history', 'ws/k') != ('take', 'migration-m4-abc123')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_completed_apply_settles_an_open_record_under_its_own_hold
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `expire_processed.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: after the last page's hold is released, the keys are listed before any hold, then the settle's own hold is taken, the key's history read under it and the settle written, then released; the record settles `deleted`.
- **real_path**: option C part 2's own command (`scripts/workspaces/expire_processed.py` `expire_processed_step` and its settle), on its injected store of fakes as the runner calls it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
