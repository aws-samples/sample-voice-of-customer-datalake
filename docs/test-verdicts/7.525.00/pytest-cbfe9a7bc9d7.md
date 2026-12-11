---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_the_turn_on_is_bound_to_the_owner_it_read
digest: 69cf7d57dd5b9cd111ddb92ab4f37c3a17edd80009309d56ebd8c4d9414bffd6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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

3h-M3's cut-over, M3-5: the opening (7.525.00), and the three fixes its carries named: its steps in
order (the routes, the counters, the last check, open writes, then the close handed the check's answer), every page
renewing the run's hold, each stop named with its step, an injected step's own reason kept in the run's report and
record, an owner who left default leaving their agents off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_the_turn_on_is_bound_to_the_owner_it_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Not bound to the owner. (voc-eval3's break, proven red at this test's own assertion by voc-eval2's run.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -275,1 +275,1 @@
- AND #owner = :owner'
+ AND (#owner = :owner OR #owner <> :owner)'
```

## Red

```
________________ test_the_turn_on_is_bound_to_the_owner_it_read ________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_open_writes.py:268: in test_the_turn_on_is_bound_to_the_owner_it_read
    assert world['store'].turn_agent_on(key, None, {'pk': f'WS#{DEFAULT}', 'sk': 'MEMBER#sub-ben'}) is False
E   AssertionError: assert True is False
E    +  where True = <function dynamodb_store.<locals>.turn_agent_on at 0xf2f8790cf8a0>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_000000000001', 'sk': 'META'}, None, {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MEMBER#sub-ben'})
E    +    where <function dynamodb_store.<locals>.turn_agent_on at 0xf2f8790cf8a0> = Store(routes=Store(query_page=<function dynamodb_store.<locals>.query_page at 0xf2f87907d640>, set_if_absent=<function...db_store.<locals>.clear at 0xf2f8790cf740>, bump_version=<function dynamodb_store.<locals>.<lambda> at 0xf2f8790cf690>).turn_agent_on
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_the_turn_on_is_bound_to_the_owner_it_read
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_the_turn_on_is_bound_to_the_owner_it_read
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: the turn on is bound to the owner it read.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
