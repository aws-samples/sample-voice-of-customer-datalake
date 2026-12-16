---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_pass_record_left_pending_is_not_done[MIGRATION#plugins]
digest: e42f7701b7a5df495a97ffc5b4b5249d4904c7de191be51e4c275958d2a5c5b4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_pass_record_left_pending_is_not_done[MIGRATION#plugins]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A one-record step's record is read as done whatever its done flag, so a pending pass record is judged instead of refused. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -333,1 +333,1 @@
-    if not record or not record.get('done'):
+    if not record:  # voc-eval2 break
```

## Red

```
________ test_a_pass_record_left_pending_is_not_done[MIGRATION#plugins] ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py:261: in test_a_pass_record_left_pending_is_not_done
    assert _verify(verify, passed) == {'status': 'refused', 'reason': 'delta_not_done',
E   AssertionError: assert {'status': 'r...verified': 2}} == {'status': 'r...p': 'plugins'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'credentials_verified': 2, 'plugins_verified': 3}}
E     Right contains 2 more items:
E     {'reason': 'delta_not_done', 'step': 'plugins'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_pass_record_left_pending_is_not_done[MIGRATION#plugins]
============================== 1 failed in 1.29s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_settings.py::test_a_pass_record_left_pending_is_not_done[MIGRATION#plugins]
============================== 1 passed in 1.24s ===============================
```

```
============================== 1 passed in 1.23s ===============================
```

```
============================== 1 passed in 1.27s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a one-record step's record is read as done whatever its done flag, so a pending pass record is judged instead of refused.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _verify(...) == {'status': 'refused', 'reason': 'delta_not_done', 'step': 'plugins'} fails with {'status': 'ready', 'summary': {...}}.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
