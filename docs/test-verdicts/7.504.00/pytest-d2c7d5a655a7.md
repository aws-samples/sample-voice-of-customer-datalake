---
item: 7.504.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_rerun_changes_nothing_more
digest: 4c86a70c56980ba976dee80ae57e6255f9d1a14de3d383a18434e69f175b60d2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-5a: the open-writes steps' engine, with no caller yet (voc-mp-e's 11:0x split; M3-5 wires it into the cut-over's run).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_rerun_changes_nothing_more
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

The turn-on leaves the migration's enabled mark in place, so a rerun turns the agents on again.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_open_writes.py b/voc-datalake/scripts/workspaces/migrate_open_writes.py
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -288,7 +288,7 @@
                     sets.append(f'#{field} = :{field}')
         return _transacted(lambda: agents.meta.client.transact_write_items(TransactItems=[
             {'Update': {'TableName': agents.name, 'Key': key,
-                        'UpdateExpression': f"SET {', '.join(sets)} REMOVE #mark, #kept", 'ConditionExpression': held,
+                        'UpdateExpression': f"SET {', '.join(sets)} REMOVE #kept", 'ConditionExpression': held,  # voc-eval break
                         'ExpressionAttributeNames': names, 'ExpressionAttributeValues': values}},
             {'ConditionCheck': {'TableName': workspaces.name, 'Key': dict(member),
                                 'ConditionExpression': f"#role IN ({', '.join(MEMBER_ROLES)})",
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_open_writes.py:156: in test_a_rerun_changes_nothing_more
E   AssertionError: assert ('ready', 0, 2, 0) == ('ready', 0, 0, 0)
E     
E     At index 2 diff: 2 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_rerun_changes_nothing_more
========================= 1 failed, 1 warning in 0.70s =========================
```

## Green

After `migrate_open_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A rerun changes nothing more.
- **Real path.** The real open-writes engine (scripts/workspaces/migrate_open_writes.py) against moto's tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the turn-on leaves the migration_enabled mark, so a rerun turns the agents on (and restamps them) again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.504.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.504.00: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer applies to the code as it is now (break text found 0 times). The Break is that rule broken the same way at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
