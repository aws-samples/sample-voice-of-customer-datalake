---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 31's frozen tip (the `tree` above) with its staged landing fix (tree 25b4f4f7) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 698db5706.

## Break

classify does not treat a participants token naming a workspace as that workspace's

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -420,7 +420,7 @@
     form = max(matches, key=Form.specificity)
     owner = (owners or {}).get(form.owner or '')
     if owner is not None:  # absent or NULL: the deployment's, as its readers read it (mcp_global_tokens.py)
-        if is_workspace_id(owner):
+        if is_workspace_id(owner) and form.family != 'participant_tokens':  # voc-eval break
             return None
         return Form(table, f'{shown_form(pk)} {form.owner}', UNPLACED, UNPLACED)
     return form
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:139: in test_a_workspaces_own_token_is_never_the_deployments
E   AssertionError: assert Form(table='voc-participants', key='TOKEN#… workspace_id', family='unplaced', kind='unplaced', personal=False, sk=None, owner=None, names_sort_key=False) is None
E    +  where Form(table='voc-participants', key='TOKEN#… workspace_id', family='unplaced', kind='unplaced', personal=False, sk=None, owner=None, names_sort_key=False) = <function classify at 0xfef87bb107d0>('voc-participants', 'TOKEN#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'RESPONSE', {'pk': 'TOKEN#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'sk':
E    +    where <function classify at 0xfef87bb107d0> = <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'>.classify
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces own token is never the deployments.
- **Real path.** The real M2 copy step (scripts/workspaces/migrate_copy.py with migration_families.py and migration_copy.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the participants' token form names no owner attribute), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
- **Judged** by voc-eval/248 on voc-lead's train 31 as 7.482.00 (at 698db5706, tree 24e83fc5), the first record of this test. The Break, Red and Green above are this run's.
