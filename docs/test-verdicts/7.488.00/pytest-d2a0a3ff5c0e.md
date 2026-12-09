---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_is_recorded_by_keyed_digest_only
digest: 2832dd05a4fbdb54be1869dc6e4b6696e1fdf6739ac74b3625855b8a6a3c2ead
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 07e3d7e4e
tree: dac327d677bc536736b42a70f0c6da6edd83d7b7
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_is_recorded_by_keyed_digest_only
```

Every run below is this command, run from the root of a scratch tree checked out at 07e3d7e4e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The step's record keeps the copied value beside its digest. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1121,1 +1121,1 @@
-        store.put_checkpoint({**record, 'digest': digest, 'done': True, 'at': now().isoformat()}, ())
+        store.put_checkpoint({**record, **one.value, 'digest': digest, 'done': True, 'at': now().isoformat()}, ())
```

## Red

```
________________ test_the_key_is_recorded_by_keyed_digest_only _________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py:120: in test_the_key_is_recorded_by_keyed_digest_only
    assert (len(record['digest']), record['done'], EXA_KEY in json.dumps(record, default=str)) == (64, True, False)
E   assert (64, True, True) == (64, True, False)
E     
E     At index 2 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_is_recorded_by_keyed_digest_only
============================== 1 failed in 1.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_is_recorded_by_keyed_digest_only
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.53s ===============================
```

```
============================== 1 passed in 1.58s ===============================
```

## Reasons

- **tests_item**: The record has a 64-character digest, is done, and never holds the key.
- **real_path**: the item's own production code (`scripts/workspaces/migrate_copy.py`), driven by `lambda/shared/test/test_migrate_copy_radar_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
