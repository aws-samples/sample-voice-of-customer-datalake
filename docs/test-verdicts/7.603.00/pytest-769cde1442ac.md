---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_rollback_accepts_a_revoke_during_the_hold_the_last_check_never_carried[token]
digest: d9bd4bd27bd4fe038de0174cf8f417bb49fae28fb0b36afabdf2760097fbdfc9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_rollback_accepts_a_revoke_during_the_hold_the_last_check_never_carried[token]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The rollback's revoke rule judges the row by its digest with revoked_at still in it, so a revoke during the hold never matches step 5's record and the rollback refuses serving_row_not_recorded instead of undoing it as revoked_in_hold. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -212,1 +212,1 @@
-    return routes.digest_before_revoke(key, row) in recorded
+    return routes.serving_digest(key, row) in recorded # voc-eval2 break
```

## Red

```
_ test_the_rollback_accepts_a_revoke_during_the_hold_the_last_check_never_carried[token] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:313: in test_the_rollback_accepts_a_revoke_during_the_hold_the_last_check_never_carried
    assert (answer.get('status'), answer.get('routes', {}).get('tokens')) == (
E   AssertionError: assert ('stopped', None) == ('ready', {'r...: 'unrouted'})
E     
E     At index 0 diff: 'stopped' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_rollback_accepts_a_revoke_during_the_hold_the_last_check_never_carried[token]
============================== 1 failed in 0.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_rollback_accepts_a_revoke_during_the_hold_the_last_check_never_carried[token]
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the rollback's revoke rule judges the row by its digest with revoked_at still in it, so a revoke during the hold never matches step 5's record and the rollback refuses serving_row_not_recorded instead of undoing it as revoked_in_hold.).
- **real_path**: it drives the product's own code (migration_unroute.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('status'), answer.get('routes', {}).get('tokens')) == ('ready', {'read': 4, 'unrouted': 3, 'revoked_in_hold': 1, 'outcome': 'unrouted'})
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
