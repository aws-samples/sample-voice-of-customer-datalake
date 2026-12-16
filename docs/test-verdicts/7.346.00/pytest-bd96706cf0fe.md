---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
digest: 3f95d99f3d0521ae3f13e5ef1c4672a35e4db26bae63f689ec87cd82e6b55b91
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
```

## Break

A finished copy's rerun answers `copied` but writes on the way: default's earliest date is lowered again, a row outside the migration's own.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2996,6 +2996,7 @@
                            names, objects=ROW_OBJECT_STEPS.get(step, frozenset()), delta=bool(store.delta))
     families, cursor, pages = state.families, state.cursor, state.pages
     if state.done:
+        store.lower_earliest_date(ws, '2000-01-01')
         return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages)
     lock = LockState()
     inline: list[str] = []  # the feedback step's objects copied now (``_object_ready``): this run's, stops included
```

## Red

```
________________ test_a_rerun_of_a_finished_copy_writes_nothing ________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:109: in test_a_rerun_of_a_finished_copy_writes_nothing
    assert {key: row for key, row in rows_by_key(deployment.aggregates).items()
E   AssertionError: assert {('USERCTX#su...rsion']}, ...} == {('USERCTX#su...rsion']}, ...}
E     
E     Omitting 9 identical items, use -vv to show
E     Left contains 1 more item:
E     {('WS#ws_01M9ZBJH753AE82TG2P4T9PDW9#METRIC#meta', 'earliest_date'): {'date': '2000-01-01',
E                                                                          'pk': 'WS#ws_01M9ZBJH753AE82TG2P4T9PDW9#METRIC#meta',
E                                                                          'sk': 'earliest_date',
E                                                                          'updated_at': '2026-12-16T12:00:00.946454+00:00'}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
============================== 1 passed in 1.30s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.24s ===============================
```

## Reasons

A rerun of a finished copy answers `copied` and writes nothing. Red when the finished copy is walked again.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 8's frozen 884cb3681 (7.365.01, voc-mp-c's no-sub test, edited this file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3): a later carry moved this test's digest, and the earlier wall (a finished copy walked again) now ends in a refusal before the test's assertion, so the same rule (a finished copy's rerun writes nothing) is broken keeping its answer. The Red and Green are this run's; the Item, Command and Reasons are the earlier verdict's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.346.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
