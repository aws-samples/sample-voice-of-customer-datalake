---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_undo_that_stops_leaves_the_mark
digest: f57ffe0426d5605a88d9cefa1f028b55560ad030492299f4653497f07f370588
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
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

M4's rollback (7.566.00, landed as 7.537.00): `migrate_rollback.py rollback` rolls back an M3 mark whose step 7 has not
begun (a held run, past its hold's end too, or a run stopped after its mark; a begun step 7 is refused forward only),
under its own hold of the lock: the comparison, the routes undone (`migration_unroute.py`: tokens and voice sessions
lose their workspace, form lookups deleted, review links written back from the saved rows, each write conditional on
the row still naming default and checked against its route's record first; no erased address is written back), one
transaction that deletes the mark and puts default's `META` back to `migrating`, the saved links dropped, the freeze's
wait, the freeze lifted, the hold's alarm deleted; a rerun after the unmark finishes the tail.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_undo_that_stops_leaves_the_mark
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An undo that stopped still clears the mark (and puts default back) before it refuses. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -325,7 +325,8 @@
     result = unrouting.unroute(steps.unroute_store, default, steps.key(default), apply=True,
                                guard=_guard(store, holder), max_pages=steps.max_pages, now=_clock(steps),
                                scan_pages=steps.scan_pages)
-    if result['status'] != 'ready':
+    if result['status'] != 'ready' and steps.unmark(default, str(checked['mark_holder']),
+                                                    str(checked['freeze_holder']), holder) is None:
         return {'status': m1.REFUSED, 'reason': UNROUTE_STOPPED, 'unroute_reason': result['reason'],
                 'unroute_step': result['stopped_at'], 'routes': result['routes']}
     undone.update(result['routes'])
```

## Red

```
___________________ test_an_undo_that_stops_leaves_the_mark ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:268: in test_an_undo_that_stops_leaves_the_mark
    report = _stopped(Rollback(script, monkeypatch, unroute=stopped), 'unroute_stopped',
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:226: in _stopped
    assert world.log == log
E   AssertionError: assert ['compare:mig...ly', 'unmark'] == ['compare:mig...nroute:apply']
E     
E     Left contains one more item: 'unmark'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_undo_that_stops_leaves_the_mark
============================== 1 failed in 1.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_an_undo_that_stops_leaves_the_mark
============================== 1 passed in 1.87s ===============================
```

```
============================== 1 passed in 1.77s ===============================
```

```
============================== 1 passed in 1.80s ===============================
```

## Reasons

- **tests_item**: An undo stopped link_copy_changed at review-links ends unroute_stopped after compare and unroute, the freeze kept, the undo's reason and step kept.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.537.00, for its own evaluator, voc-eval2: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_rollback.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
