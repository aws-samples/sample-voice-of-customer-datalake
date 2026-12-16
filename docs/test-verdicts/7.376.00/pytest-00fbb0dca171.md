---
item: 7.376.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_an_event_whose_memory_the_deployment_does_not_hold_refuses_the_step[True]
digest: 72d9ec7ee17598c0f6ce22f049a19e4b8c5e0a54d67fdde40051a9eeae2122ec
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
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

3h-M2's memory and conversations copies (7.368.00, 7.369.00): the follow-ups train 9's carry deferred.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_an_event_whose_memory_the_deployment_does_not_hold_refuses_the_step[True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

An event whose memory the deployment does not hold is copied.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2540,7 +2540,7 @@
             return
         if self._ids is None or not events <= self._ids:
             self._ids = self._read()
-        if not events <= self._ids:
+        if False:
             raise copier.ItemRefused('memory', ORPHAN_EVENT)
 
     def _read(self) -> frozenset[str]:
```

## Red

```
_ test_an_event_whose_memory_the_deployment_does_not_hold_refuses_the_step[True] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:173: in test_an_event_whose_memory_the_deployment_does_not_hold_refuses_the_step
    _assert_refused(script, deployment, {'pk': 'MEMEVT#mem_gone', 'sk': 'x#1', 'action': 'created'}, 'orphan_event',
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py:68: in _assert_refused
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'memory')
E   AssertionError: assert ('ready', None, None) == ('refused', '...nt', 'memory')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_an_event_whose_memory_the_deployment_does_not_hold_refuses_the_step[True]
============================== 1 failed in 2.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_memory.py::test_an_event_whose_memory_the_deployment_does_not_hold_refuses_the_step[True]
============================== 1 passed in 1.25s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **Tests the item.** An event whose memory the deployment does not hold refuses the step.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (an event whose memory the deployment does not hold is copied), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.376.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.376.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
