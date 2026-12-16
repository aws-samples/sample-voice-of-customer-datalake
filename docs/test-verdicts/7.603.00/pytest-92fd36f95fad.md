---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_in_default_during_the_hold_is_a_note_and_named_for_the_write_back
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_in_default_during_the_hold_is_a_note_and_named_for_the_write_back
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The person named for the write-back carries the source copy's (missing) unsubscribed_at instead of the opt-out's own time in default. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -195,1 +195,1 @@
-'unsubscribed_at': str(there['unsubscribed_at']), 'updated_at': str(there['updated_at'])})
+'unsubscribed_at': str(copied.get('unsubscribed_at')), 'updated_at': str(there['updated_at'])}) # voc-eval2 break
```

## Red

```
_ test_an_opt_out_in_default_during_the_hold_is_a_note_and_named_for_the_write_back _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:88: in test_an_opt_out_in_default_during_the_hold_is_a_note_and_named_for_the_write_back
    assert answer.get('unsubscribed_back') == [
E   AssertionError: assert [{'table': 'v... 'None', ...}] == [{'table': 'v...+00:00', ...}]
E     
E     At index 0 diff: {'table': 'voc-participants', 'pk': 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': 'None', 'updated_at': '2026-12-15T12:00:00.810345+00:00'} != {'table': 'voc-participants', 'pk': 'PERSON#per_1', 'sk': 'META', 'unsubscribed_at': '2026-12-15T12:00:00.810345+00:00', 'updated_at': '2026-12-15T12:00:00.810345+00:00'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_in_default_during_the_hold_is_a_note_and_named_for_the_write_back
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_an_opt_out_in_default_during_the_hold_is_a_note_and_named_for_the_write_back
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the person named for the write-back carries the source copy's (missing) unsubscribed_at instead of the opt-out's own time in default.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert answer.get('unsubscribed_back') == [
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
