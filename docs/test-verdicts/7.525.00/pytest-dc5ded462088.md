---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_member_row_gone_between_the_read_and_the_write_refuses_the_turn_on
digest: df28f491e7ba796fbcd9dc71212e096ff2ed837bf0c850c7f3a642b8d1b7e309
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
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

3h-M3's cut-over, M3-5: the opening (7.525.00), and the three fixes its carries named: its steps in
order (the routes, the counters, the last check, open writes, then the close handed the check's answer), every page
renewing the run's hold, each stop named with its step, an injected step's own reason kept in the run's report and
record, an owner who left default leaving their agents off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_member_row_gone_between_the_read_and_the_write_refuses_the_turn_on
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A gone member row passes. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.) In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_open_writes.py b/voc-datalake/scripts/workspaces/migrate_open_writes.py
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -289,7 +289,7 @@
                         'UpdateExpression': f"SET {', '.join(sets)} REMOVE #mark, #kept", 'ConditionExpression': held,
                         'ExpressionAttributeNames': names, 'ExpressionAttributeValues': values}},
             {'ConditionCheck': {'TableName': workspaces.name, 'Key': dict(member),
-                                'ConditionExpression': f"#role IN ({', '.join(MEMBER_ROLES)})",
+                                'ConditionExpression': f"attribute_not_exists(#role) OR #role IN ({', '.join(MEMBER_ROLES)})",
                                 'ExpressionAttributeNames': {'#role': 'role'},
                                 'ExpressionAttributeValues': {f':{role}': role for role in sorted(ROLES)}}}]))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_open_writes.py:254: in test_a_member_row_gone_between_the_read_and_the_write_refuses_the_turn_on
E   AssertionError: assert True is False
E    +  where True = <function dynamodb_store.<locals>.turn_agent_on at 0xe2fb97befa00>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_000000000001', 'sk': 'META'}, None, {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MEMBER#sub-ada'})
E    +    where <function dynamodb_store.<locals>.turn_agent_on at 0xe2fb97befa00> = Store(routes=Store(query_page=<function dynamodb_store.<locals>.query_page at 0xe2fb97bb5430>, scan_page=<function dyn...db_store.<locals>.clear at 0xe2fb97bef8a0>, bump_version=<function dynamodb_store.<locals>.<lambda> at 0xe2fb97bef7f0>).turn_agent_on
FAILED voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_member_row_gone_between_the_read_and_the_write_refuses_the_turn_on
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `migrate_open_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: a member row gone between the read and the write refuses the turn on.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
