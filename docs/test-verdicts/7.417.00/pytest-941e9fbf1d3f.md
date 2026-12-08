---
item: 7.417.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_another_voc_agents_family_keeps_the_workspace_prefix_rule
digest: 8e1c52c95518ef706d6fed3d8ad7b8a90e788ca0869295f4ec5efc0f4b9db3f5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, part 2 (E3): M2's engineering-agents step copies the engineering agents' rows in voc-agents into default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_another_voc_agents_family_keeps_the_workspace_prefix_rule
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

Another family's row keeps its key, not default's `WS#{d}#` prefix.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -182,7 +182,7 @@
             elif value.startswith('WS#'):
                 raise ItemNamesWorkspace(family)
             else:
-                copied[name] = prefix + value
+                copied[name] = value
         else:
             copied[name] = value
     copied[MIGRATED_FROM] = {name: item.get(name, '') for name in table_keys(table)}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py:166: in test_another_voc_agents_family_keeps_the_workspace_prefix_rule
E   AssertionError: assert ('AGENT#a1', 'AGENTS') == ('WS#ws_01JC3...6C7D8#AGENTS')
E     
E     At index 0 diff: 'AGENT#a1' != 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#a1'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py::test_another_voc_agents_family_keeps_the_workspace_prefix_rule
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_agents.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Another voc agents family keeps the workspace prefix rule.
- **Real path.** The real operator step (`migrate_copy.py engineering-agents`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (another family's row keeps its key, not default's `WS#{d}#` prefix), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.417.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.417.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.417.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
