---
item: 7.427.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_the_copies_are_defaults_rows_to_m1
digest: c08d44b3944e3883085c7d2999777ca9caf9469827e9dd5615dcc211bac04775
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

3h-M2's copy of the deployment's Radar into default: its scan, each brand's scan state and release timeline, and the settings a workspace has of its own.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_the_copies_are_defaults_rows_to_m1
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `if WORKSPACE_KEY.match(pk) or (table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk)):` became `if table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk):  # voc-eval3 break: a workspace's row placed`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 60113dcbd..43e8f41cf 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -423,7 +423,7 @@
     """The form a row of ``table`` is, the most specific match; None for a workspace's row (its key, or the owner
     attribute its form names holding a workspace id); an unplaced Form else (an owner attribute holding anything but
     a workspace id too: a row its readers refuse, never the deployment's)."""
-    if WORKSPACE_KEY.match(pk) or (table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk)):
+    if table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk):  # voc-eval3 break: a workspace's row placed
         return None
     matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]
     if not matches:
```

## Red

```
___________________ test_the_copies_are_defaults_rows_to_m1 ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:189: in test_the_copies_are_defaults_rows_to_m1
    assert defaults_rows_to_m1(script, TABLE, _copies(deployment))
E   AssertionError: assert False
E    +  where False = defaults_rows_to_m1(<module 'migrate_copy' from '<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py'>, 'voc-radar', {('WS#ws_01M9ZBJH6BSZFK8FJXJQ8ACKGZ#RADARSCAN', 'LAST'): {'pk': 'WS#ws_01M9ZBJH6BSZFK8FJXJQ8ACKGZ#RADARSCAN', 'sk': 'L...XJQ8ACKGZ#RADARSCAN#acme', 'migrated_from': {'pk': 'RADARSCAN#acme'}, 'migrated_at': '2026-12-07T12:00:00+00:00'}, ...})
E    +    where {('WS#ws_01M9ZBJH6BSZFK8FJXJQ8ACKGZ#RADARSCAN', 'LAST'): {'pk': 'WS#ws_01M9ZBJH6BSZFK8FJXJQ8ACKGZ#RADARSCAN', 'sk': 'L...XJQ8ACKGZ#RADARSCAN#acme', 'migrated_from': {'pk': 'RADARSCAN#acme'}, 'migrated_at': '2026-12-07T12:00:00+00:00'}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf98b6503d6f0>, meta=<function store_fo...workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), tables={'voc-radar': dynamodb.Table(name='voc-radar')}))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_the_copies_are_defaults_rows_to_m1
============================== 1 failed in 1.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_the_copies_are_defaults_rows_to_m1
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

`test_the_copies_are_defaults_rows_to_m1`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
