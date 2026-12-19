---
item: 7.504.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_an_agent_changed_meanwhile_is_counted_never_overwritten
digest: df28f491e7ba796fbcd9dc71212e096ff2ed837bf0c850c7f3a642b8d1b7e309
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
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

3h-M3, slice M3-5a: the open-writes steps' engine, with no caller yet (voc-mp-e's 11:0x split; M3-5 wires it into the cut-over's run).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_an_agent_changed_meanwhile_is_counted_never_overwritten
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

A refused turn-on (an agent changed meanwhile) is counted enabled instead of changed.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_open_writes.py b/voc-datalake/scripts/workspaces/migrate_open_writes.py
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -179,7 +179,7 @@
         if kept is not None and not isinstance(kept, Mapping):
             counts['malformed'] += 1
             return
-        if apply and not store.turn_agent_on(key, kept, member):
+        if apply and store.turn_agent_on(key, kept, member) is None:  # voc-eval break
             counts['changed'] += 1
             return
         counts['enabled'] += 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_open_writes.py:236: in test_an_agent_changed_meanwhile_is_counted_never_overwritten
E   AssertionError: assert ('ready', 2, 0) == ('ready', 0, 2)
E     
E     At index 1 diff: 2 != 0
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_an_agent_changed_meanwhile_is_counted_never_overwritten
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migrate_open_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

## Reasons

- **Tests the item.** An agent changed meanwhile is counted never overwritten.
- **Real path.** The real open-writes engine (scripts/workspaces/migrate_open_writes.py) against moto's tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a refused turn-on is seen only as None, so a False answer counts the agent enabled), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.504.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.504.00: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer applies to the code as it is now (break text found 0 times). The Break is that rule broken the same way at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.504.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.504.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.504.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
