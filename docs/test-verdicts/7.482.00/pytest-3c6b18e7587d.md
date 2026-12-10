---
item: 7.482.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
digest: 4345b6c165e6f06cfe1f89457e72ed01edd74c0e5fe6f3a032f33dca3271c2f1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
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
@@ -432,7 +432,7 @@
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
_____________ test_a_workspaces_own_token_is_never_the_deployments _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py:148: in test_a_workspaces_own_token_is_never_the_deployments
    assert families.classify('voc-participants', theirs['pk'], theirs['sk'], theirs) is None
E   AssertionError: assert Form(table='voc-participants', key='TOKEN#… workspace_id', family='unplaced', kind='unplaced', personal=False, sk=None, owner=None, names_sort_key=False) is None
E    +  where Form(table='voc-participants', key='TOKEN#… workspace_id', family='unplaced', kind='unplaced', personal=False, sk=None, owner=None, names_sort_key=False) = <function classify at 0xf0dc63b8c1a0>('voc-participants', 'TOKEN#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'RESPONSE', {'pk': 'TOKEN#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'sk': 'RESPONSE', 'ask_id': 'ask_0123456789abcdef', 'person_id': 'per_0123456789abcdef', ...})
E    +    where <function classify at 0xf0dc63b8c1a0> = <module 'migration_families' from '<scratch>/voc-datalake/scripts/workspaces/migration_families.py'>.classify
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_participant_asks.py::test_a_workspaces_own_token_is_never_the_deployments
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.46s ===============================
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
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 39 (at b00a9ee68) as 7.482.00, taken for voc-eval3/1 (voc-lead's 05:14 split: the delta-world moves of f949d4a93): a later carry edited this test's file or its chain, which moved its digest.
