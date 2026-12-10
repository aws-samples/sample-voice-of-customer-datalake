---
item: 7.537.00
test: voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_an_address_erased_from_defaults_copy_is_never_written_back[done]
digest: 647bbf9b04759ff667275d912d4f39aaa90c92609e6b3304c0585dc127c985d0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 37139a4a8
tree: 0531b4c53ac919973ba925cff6e893fb645e8f95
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_an_address_erased_from_defaults_copy_is_never_written_back[done]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 40 tree (37139a4a8), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A link's audience is not among the fields an erasure judges, so the saved audience, with the erased address, goes back. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -77,1 +77,1 @@
-ERASED_LINK_FIELDS: Final = ('audience', 'created_by_name', 'revoked_by', 'revoked')
+ERASED_LINK_FIELDS: Final = ('created_by_name', 'revoked_by', 'revoked')
```

## Red

```
____ test_an_address_erased_from_defaults_copy_is_never_written_back[done] _____
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py:197: in test_an_address_erased_from_defaults_copy_is_never_written_back
    assert 'reviewer@example.com' not in str(restored)
E   assert 'reviewer@example.com' not in "{'pk': 'DOC...oked': True}"
E     
E     'reviewer@example.com' is contained here:
E       mails': ['reviewer@example.com']}, 'ttl': Decimal('1798761600'), 'created_by_name': 'Ada', 'revoked_by': 'an erasure', 'revoked': True}
E     ?           ++++++++++++++++++++
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_an_address_erased_from_defaults_copy_is_never_written_back[done]
============================== 1 failed in 1.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_an_address_erased_from_defaults_copy_is_never_written_back[done]
============================== 1 passed in 1.05s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

## Reasons

- **tests_item**: With the erasure's outcome recorded, the undo is ready, one link scrubbed, and the restored link holds no erased address, the copy's audience and revoked, its own secret, no workspace_id.
- **real_path**: M4's rollback's own code (`scripts/workspaces/migrate_rollback.py`, `scripts/workspaces/migration_unroute.py`) through its store's real wiring on moto, with the step 5 routes applied first by the cut-over's own code.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
