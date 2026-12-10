---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
digest: 9e783d941e6800d25637bd40007517d2368ee9e494202ef36863bb2751834691
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: ecf475a6b9eed8a5a65f6e4417f2c42d4dfe362c
tree: 4bba21eed95d3a62f8bb4655ec2d07238d9102fa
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_____________ test_a_workspaces_own_token_is_never_the_deployments _____________
voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:147: in test_a_workspaces_own_token_is_never_the_deployments
    assert families.classify('voc-participants', theirs['pk'], theirs['sk'], theirs) is None
E   AssertionError: assert Form(table='voc-participants', key='TOKEN#… workspace_id', family='unplaced', kind='unplaced', personal=False, sk=None, owner=None, names_sort_key=False) is None
E    +  where Form(table='voc-participants', key='TOKEN#… workspace_id', family='unplaced', kind='unplaced', personal=False, sk=None, owner=None, names_sort_key=False) = <function classify at 0xf2cf7eda4040>('voc-participants', 'TOKEN#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'RESPONSE', {'pk': 'TOKEN#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'sk': 'RESPONSE', 'ask_id': 'ask_0123456789abcdef', 'person_id': 'per_0123456789abcdef', ...})
E    +    where <function classify at 0xf2cf7eda4040> = <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'>.classify
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
============================== 1 failed in 0.52s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py .  [100%]

============================== 1 passed in 0.59s ===============================
```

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
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval (its 09:06): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
