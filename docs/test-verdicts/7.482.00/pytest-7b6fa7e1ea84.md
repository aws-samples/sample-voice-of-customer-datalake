---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_dry_run_counts_the_asks_rows_and_writes_nothing
digest: 46f0e4b26213409d7efe16f03f534b9c71e2190c2197715f6a98a686e1c7c67b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 698db5706
tree: 24e83fc53cad32a17c126eb4da1c7d847a208ec9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M2 copies the deployment's asks into default: each ask's partition, its recipients and their mirrors land on default's workspace form (7.482.00), each partition listed in default's index first, and p…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_dry_run_counts_the_asks_rows_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

the dry run counts one row fewer for participant_asks

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2025,7 +2025,7 @@
         by_family = _family_rows(items, table, names)
         _rewrite_page(by_family, transforms, table, ws, '')
         for name, rows in by_family.items():
-            counts[name] += len(rows)
+            counts[name] += len(rows) - (name == 'participant_asks')  # voc-eval break
         guard(by_family)  # after the rules, as --apply's page checks them
         _registries_read(step, guard)  # a registered, link or library step fails closed here too, as in --apply
         _links_read(step, guard)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:72: in test_a_dry_run_counts_the_asks_rows_and_writes_nothing
E   AssertionError: assert ('ready', 'wo...ant_asks': 2}) == ('ready', 'wo...ant_asks': 3})
E     
E     At index 2 diff: {'participant_asks': 2} != {'participant_asks': 3}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_dry_run_counts_the_asks_rows_and_writes_nothing
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A dry run counts the asks rows and writes nothing.
- **Real path.** The real M2 copy step (scripts/workspaces/migrate_copy.py with migration_families.py and migration_copy.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the dry run counts one row fewer for participant_asks), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
