---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_carry_record_vouches_for_nothing_to_the_rollback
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_carry_record_vouches_for_nothing_to_the_rollback
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The rollback reads the carry records' digests beside step 5's pages, so a forged revoked# record naming the widened grant's digest vouches for it and the rollback undoes it instead of refusing serving_row_not_recorded. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -176,1 +176,1 @@
-        digests.update(digest for row in rows if 'digests' in row and not str(row['sk']).startswith(carries)
+        digests.update(digest for row in rows if 'digests' in row # voc-eval2 break
```

## Red

```
___________ test_a_carry_record_vouches_for_nothing_to_the_rollback ____________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:366: in test_a_carry_record_vouches_for_nothing_to_the_rollback
    assert (answer.get('status'), answer.get('reason'), answer.get('checked')) == (
E   AssertionError: assert ('ready', None, None) == ('stopped', '...corded', True)
E     
E     At index 0 diff: 'ready' != 'stopped'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_carry_record_vouches_for_nothing_to_the_rollback
============================== 1 failed in 0.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_carry_record_vouches_for_nothing_to_the_rollback
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the rollback reads the carry records' digests beside step 5's pages, so a forged revoked# record naming the widened grant's digest vouches for it and the rollback undoes it instead of refusing serving_row_not_recorded.).
- **real_path**: it drives the product's own code (migration_unroute.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer.get('status'), answer.get('reason'), answer.get('checked')) == ('stopped', 'serving_row_not_recorded', True)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
