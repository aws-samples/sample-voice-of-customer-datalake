---
item: 7.428.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_the_copies_are_defaults_rows_to_m1
digest: c42fd2279ef095384036a095e90356295b112fdc1675991df66b33a18cf765ea
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the deployment's agents and workflows into default (their runs stay a blocker until 3g3-r).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_the_copies_are_defaults_rows_to_m1
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `if WORKSPACE_KEY.match(pk) or (table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk)):` became `if table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk):  # voc-eval3 break: a workspace's row placed`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py:202: in test_the_copies_are_defaults_rows_to_m1
E   AssertionError: assert False
E    +  where False = defaults_rows_to_m1(<module 'migrate_copy' from 'voc-datalake/scripts/workspaces/migrate_copy.py'>, 'voc-agents', {('WS#ws_01M9QMCC48G23Q7FDERENJZB4R#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...789ab', 'migrated_from': {'pk': 'AGENT#ag_0123456789ab'}, 'migrated_at': '2026-12-13T12:00:00.696360+00:00', ...}, ...})
E    +    where {('WS#ws_01M9QMCC48G23Q7FDERENJZB4R#AGENT#ag_0123456789ab', 'LOG#2026-12-01T09:00:00.000000+00:00#0a1b2c3d'): {'pk': '...789ab', 'migrated_from': {'pk': 'AGENT#ag_0123456789ab'}, 'migrated_at': '2026-12-13T12:00:00.696360+00:00', ...}, ...} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfb92ad21ba00>, meta=<function store_fo...rkspaces'), 
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_agents.py::test_the_copies_are_defaults_rows_to_m1
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_agents.py .            [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_the_copies_are_defaults_rows_to_m1`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5), for its own evaluator, voc-eval3: train 58 (7.582.00 to 7.591.00) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
