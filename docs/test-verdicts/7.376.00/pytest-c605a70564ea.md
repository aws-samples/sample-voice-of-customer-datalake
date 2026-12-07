---
item: 7.376.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_stopped_runs_marker_is_never_copied
digest: d7ff9406c0203ee1de05f6335a48356066b5443f10e8787826e90586b48610c2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
@@ -91,7 +91,8 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys)
+    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys
+                 if sk != 'RUNCANCEL#')
 
 
 _AGG, _PRJ = 'voc-aggregates', 'voc-projects'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py F     [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py:197: in test_a_stopped_runs_marker_is_never_copied
E   AssertionError: assert ('WS#ws_01M9860244PP1BFRGSAJRATYAM#USER#sub-ada', 'RUNCANCEL#c1') not in {('WS#ws_01M9860244PP1BFRGSAJRATYAM#CONVERSANTS', 'sub-ada'): {'pk': 'WS#ws_01M9860244PP1BFRGSAJRATYAM#CONVERSANTS', '... 'cancelled_at': '2026-12-01T09:01:00+00:00', 'migrated_from': {'pk': 'USER#sub-ada', 'sk': 'RUNCANCEL#c1'}, ...}, ...}
E    +  where {('WS#ws_01M9860244PP1BFRGSAJRATYAM#CONVERSANTS', 'sub-ada'): {'pk': 'WS#ws_01M9860244PP1BFRGSAJRATYAM#CONVERSANTS', '... 'cancelled_at': '2026-12-01T09:01:00+00:00', 'migrated_from': {'pk': 'USER#sub-ada', 'sk': 'RUNCANCEL#c1'}, ...}, ...} = _defaults(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf6e5f2426090>, meta=<function store_fo...gregates=dyn
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py::test_a_stopped_runs_marker_is_never_copied
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_conversations.py .     [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stopped runs marker is never copied.
- **Real path.** The real copy step (`scripts/workspaces/migrate_copy.py`, its engine and the family table) over moto tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a stopped run's RUNCANCEL# marker is copied with the conversations), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.376.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.376.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.376.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
