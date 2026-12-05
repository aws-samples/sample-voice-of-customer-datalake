---
item: 7.314.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_room_votes_routing_row_is_its_workspaces
digest: e4ad95b74178afec397817cccff4587bf1996e7ef75cba31ac42ec064312955a
verdict: ACCEPT
evaluator: voc-eval/229
author: voc-mp-d/author
sha: 7b9add4b5
tree: e67ee2501c24e17224e6f4dd6911d43a613133f7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-4 of the migration into default: the dry run's row families after the room votes (V1) and the design system's objects: a room vote's sessions are ttl and its routing row a workspace's, by the workspace it names; the design system's settings a blocker (no M2 step copies its objects yet), counted as holding a person's data; the migration lock kept.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_room_votes_routing_row_is_its_workspaces
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 7b9add4b5, the carry's HEAD.

## Break

A room vote's routing row (`VOTE#`) names no owner attribute: a workspace's counts as the deployment's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -87,7 +87,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner) for key in keys)
+    return tuple(Form(table, key, family, kind, personal, sk, None if key == 'VOTE#' else owner) for key in keys)
 
 
 _AGG, _PRJ = 'voc-aggregates', 'voc-projects'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1348: in test_a_room_votes_routing_row_is_its_workspaces
E   AssertionError: assert Form(table='voc-aggregates', key='VOTE#', family='voting_sessions', kind='ttl', personal=False, sk=None, owner=None) is None
E    +  where Form(table='voc-aggregates', key='VOTE#', family='voting_sessions', kind='ttl', personal=False, sk=None, owner=None) = <function classify at 0xf961ff830f60>('voc-aggregates', 'VOTE#sess_1', 'META', {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'})
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_room_votes_routing_row_is_its_workspaces
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A room votes routing row is its workspaces.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, `migration_families.py`), the migration lock (`shared/migration_lock.py`) and the retention erasure (`jobs/retention`: its handler, runs and migration hold) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a room vote's routing row (`VOTE#`) names no owner attribute: a workspace's counts as the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/229 on voc-lead's carry of voc-mp-d's M1b-4 and preconditions 8 and 7 as 7.314.00 (at 7b9add4b5, tree e67ee250), the first record of this test: the Break, Red and Green above are this run's.
