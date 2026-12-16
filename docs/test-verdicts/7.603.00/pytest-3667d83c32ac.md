---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
digest: 70c29d26047030654279c8d6d5b5c53862bacbed3d523fe3c74a6468c4ded44c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The write-back sets the deployment row's unsubscribed_at from its old updated_at instead of the opt-out's time, so the row does not get mark_unsubscribed's fields as default had them. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -406,1 +406,1 @@
-unsubscribed_at = if_not_exists(unsubscribed_at, :at), '
+unsubscribed_at = if_not_exists(updated_at, :at), ' # voc-eval2 break
```

## Red

```
_ test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:115: in test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
    assert {name: person.get(name) for name in ('status', 'unsubscribed_at', 'updated_at')} == {
E   AssertionError: assert {'status': 'u...961210+00:00'} == {'status': 'u...961210+00:00'}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'unsubscribed_at': '2026-12-01T00:00:00+00:00'} != {'unsubscribed_at': '2026-12-15T12:00:00.961210+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
============================== 1 failed in 1.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the write-back sets the deployment row's unsubscribed_at from its old updated_at instead of the opt-out's time, so the row does not get mark_unsubscribed's fields as default had them.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {name: person.get(name) for name in ('status', 'unsubscribed_at', 'updated_at')} == {
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
