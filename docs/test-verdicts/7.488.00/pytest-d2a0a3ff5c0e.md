---
item: 7.488.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_is_recorded_by_keyed_digest_only
digest: 15ec0012d7132a9bd1050450868b0d6b5246ec3c938ffc3a13ef62c83a339b76
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The step's record keeps the copied value beside its digest. (Refitted at train 47's (A), 688a5a0a4: _copy_credential's done record now also carries CLEARED; `**one.value` goes beside the digest as before.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1366,1 +1366,1 @@
-        store.put_checkpoint({**record, 'digest': digest, 'done': True, **({CLEARED: cleared} if cleared else {}),
+        store.put_checkpoint({**record, **one.value, 'digest': digest, 'done': True, **({CLEARED: cleared} if cleared else {}),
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
============================== 1 failed in 1.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar_exa.py::test_the_key_is_recorded_by_keyed_digest_only
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

## Reasons

- **tests_item**: The record has a 64-character digest, is done, and never holds the key.
- **real_path**: the item's own production code (`scripts/workspaces/migrate_copy.py`), driven by `lambda/shared/test/test_migrate_copy_radar_exa.py` through its real path (the handler, the scan, the migration step or the store's wiring, on moto or its stand-ins).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
