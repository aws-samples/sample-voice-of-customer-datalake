---
item: 7.376.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_stopped_runs_marker_is_never_copied
digest: e4eae9de98d13c8a4e66115ed41129c25b8567ca3598bf9a7dc141bd5a93225d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_stopped_runs_marker_is_never_copied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

A stopped run's RUNCANCEL# marker is copied with the conversations.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -94,7 +94,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None, names_sort_key: bool = False) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)
+    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys if sk != 'RUNCANCEL#')
 
 
 #: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
```

## Red

```
__________________ test_a_stopped_runs_marker_is_never_copied __________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:197: in test_a_stopped_runs_marker_is_never_copied
    assert (f'WS#{deployment.ws}#USER#sub-ada', 'RUNCANCEL#c1') not in _defaults(deployment)
E   AssertionError: assert ('WS#ws_01M9ZBJH6AQ2MFB98EXT7197RQ#USER#sub-ada', 'RUNCANCEL#c1') not in {('WS#ws_01M9ZBJH6AQ2MFB98EXT7197RQ#CONVERSANTS', 'sub-ada'): {'pk': 'WS#ws_01M9ZBJH6AQ2MFB98EXT7197RQ#CONVERSANTS', '... 'cancelled_at': '2026-12-01T09:01:00+00:00', 'migrated_from': {'pk': 'USER#sub-ada', 'sk': 'RUNCANCEL#c1'}, ...}, ...}
E    +  where {('WS#ws_01M9ZBJH6AQ2MFB98EXT7197RQ#CONVERSANTS', 'sub-ada'): {'pk': 'WS#ws_01M9ZBJH6AQ2MFB98EXT7197RQ#CONVERSANTS', '... 'cancelled_at': '2026-12-01T09:01:00+00:00', 'migrated_from': {'pk': 'USER#sub-ada', 'sk': 'RUNCANCEL#c1'}, ...}, ...} = _defaults(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xff8654941430>, meta=<function store_fo...gregates=dynamodb.Table(name='voc-aggregates'), tables={'voc-conversations': dynamodb.Table(name='voc-conversations')}))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_stopped_runs_marker_is_never_copied
============================== 1 failed in 1.00s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_stopped_runs_marker_is_never_copied
============================== 1 passed in 1.49s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

- **Tests the item.** A stopped runs marker is never copied.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a stopped run's RUNCANCEL# marker is copied with the conversations), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.376.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.376.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
