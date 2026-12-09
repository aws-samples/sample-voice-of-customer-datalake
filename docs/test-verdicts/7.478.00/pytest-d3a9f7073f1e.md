---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_completed_apply_settles_an_open_record_under_its_own_hold
digest: 734b0790de37dc05c64982aef4cdaaf28a46aac466097110b1b8bf0f8c15474e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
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
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -343,2 +343,3 @@
-    stopped = _held(store.lock, holder, work, lock, stop)
-    if stopped is None and unresolved:
+    work()
+    stopped = _held(store.lock, holder, lambda: None, lock, stop)
+    if stopped is None and unresolved:
```

## Red

```
_______ test_a_completed_apply_settles_an_open_record_under_its_own_hold _______
<scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py:324: in test_a_completed_apply_settles_an_open_record_under_its_own_hold
    assert world.events[-5:] == [('key_names', ['x']), ('take', HOLDER), ('history', 'ws/k'),
E   AssertionError: assert [('key_names'...n-m4-abc123')] == [('key_names'...n-m4-abc123')]
E     
E     At index 1 diff: ('history', 'ws/k') != ('take', 'migration-m4-abc123')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_completed_apply_settles_an_open_record_under_its_own_hold
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_completed_apply_settles_an_open_record_under_its_own_hold
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: after the last page's hold is released, the keys are listed before any hold, then the settle's own hold is taken, the key's history read under it and the settle written, then released; the record settles `deleted`.
- **real_path**: option C part 2's own command (`scripts/workspaces/expire_processed.py` `expire_processed_step` and its settle), on its injected store of fakes as the runner calls it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
